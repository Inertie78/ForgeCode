# tools/system/auto_refactor/analyzer.py

"""
Analyse AST pour détecter les fonctions complexes splitables.

Responsabilité :
    - Parser le code source Python
    - Calculer la complexité cyclomatique de chaque fonction
    - Identifier le pattern "guards + corps" (candidats au split)
    - Retourner les informations nécessaires au splitter

Design :
    - Utilise `ast` standard (pas tree-sitter)
    - Complexité calculée manuellement (pas radon sur le fichier)
      → permet de traiter fonction par fonction, avec précision
    - Détection de pattern par inspection des nodes If/Return
    - Skip les docstrings en début de body

Périmètre v1 :
    - Fonctions et méthodes (function/method/classmethod/staticmethod)
    - Pattern "guards + corps" uniquement
    - Pas de closures, pas de lambdas
"""

from __future__ import annotations

import ast
from dataclasses import dataclass, field
from typing import Optional


# ============================================================================
# CONSTANTES
# ============================================================================

# Seuils radon (cyclomatic complexity → rank)
_RANK_THRESHOLDS: dict[str, int] = {
    "A": 5,     # 1-5
    "B": 10,    # 6-10
    "C": 20,    # 11-20
    "D": 30,    # 21-30
    "E": 40,    # 31-40
    "F": 10**9, # 41+
}

# Nombre minimal de guards consécutifs pour considérer un split
_MIN_GUARDS = 2

# Nombre minimal de statements dans la phase 2 (corps).
# 3 = évite les splits qui produisent un helper trivial
# (`return True` seul) — ces cas ne réduisent pas vraiment la complexité.
# Documenté : dette #29-bis (split en cascade) pour cc=11 résiduel.
_MIN_PHASE2_STATEMENTS = 3


# ============================================================================
# DATACLASSES
# ============================================================================


@dataclass
class FunctionContext:
    """Contexte d'une fonction (method / classmethod / staticmethod / top-level)."""

    is_method: bool = False
    is_classmethod: bool = False
    is_staticmethod: bool = False
    class_name: Optional[str] = None

    @property
    def helper_call_prefix(self) -> str:
        """
        Préfixe d'appel du helper selon le contexte.

        - instance method   → "self."
        - classmethod       → "cls."
        - staticmethod      → ""
        - top-level func    → ""
        """
        if self.is_staticmethod:
            return ""
        if self.is_classmethod:
            return "cls."
        if self.is_method:
            return "self."
        return ""


@dataclass
class Guard:
    """Un `if <cond>: return <val>` (guard d'entrée)."""

    test_src: str       # code source du test (ex: "self.email is None")
    return_src: str     # code source du return (ex: "False")
    lineno: int


@dataclass
class FunctionPattern:
    """
    Résultat de l'analyse d'une fonction :

    - Détermine si elle est splitable (pattern guards + corps)
    - Si oui, expose :
        - la liste des guards (à conserver dans la fonction principale)
        - le code source du corps (à déplacer dans un helper)
    """

    # Identité
    name: str
    qualname: str                 # ex: "User.is_valid"
    lineno: int
    end_lineno: int

    # Complexité
    complexity: int
    rank: str

    # Contexte
    context: FunctionContext = field(default_factory=FunctionContext)

    # Pattern détecté
    is_splittable: bool = False
    guards: list[Guard] = field(default_factory=list)
    body_source: str = ""         # code source du corps (phase 2)

    # Raison de non-split (debug)
    skip_reason: Optional[str] = None


# ============================================================================
# COMPLEXITÉ
# ============================================================================


def _rank_from_complexity(complexity: int) -> str:
    """Retourne le rank radon associé à une complexité."""
    for rank, threshold in _RANK_THRESHOLDS.items():
        if complexity <= threshold:
            return rank
    return "F"


def _count_complexity(node: ast.AST) -> int:
    """
    Compte la complexité cyclomatique d'un node.

    Règles radon simplifiées :
        - 1 point de base
        + 1 par If / For / While / ExceptHandler / With
        + 1 par BoolOp (and / or) — par opérateur
        + 1 par IfExp (a if cond else b)
        + 1 par comprehension
    """
    complexity = 1

    for child in ast.walk(node):
        # Ne pas descendre dans les fonctions imbriquées
        if isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef)):
            if child is not node:
                continue

        if isinstance(
            child,
            (
                ast.If,
                ast.For,
                ast.AsyncFor,
                ast.While,
                ast.ExceptHandler,
                ast.With,
                ast.AsyncWith,
                ast.IfExp,
                ast.comprehension,
            ),
        ):
            complexity += 1
        elif isinstance(child, ast.BoolOp):
            # `a and b and c` → 2 opérateurs → +2
            complexity += len(child.values) - 1

    return complexity


# ============================================================================
# DÉTECTION DU CONTEXTE
# ============================================================================


def _detect_context(
    node: ast.FunctionDef | ast.AsyncFunctionDef,
    parent_class: Optional[str],
) -> FunctionContext:
    """
    Détecte le contexte de la fonction.

    Args:
        node: le node de la fonction
        parent_class: nom de la classe parente (si la fonction est dans
                      une classe), None sinon
    """
    if parent_class is None:
        return FunctionContext()

    # Méthode dans une classe → analyser les décorateurs
    for dec in node.decorator_list:
        dec_name = _decorator_name(dec)
        if dec_name == "classmethod":
            return FunctionContext(
                is_classmethod=True, class_name=parent_class,
            )
        if dec_name == "staticmethod":
            return FunctionContext(
                is_staticmethod=True, class_name=parent_class,
            )

    # Méthode d'instance par défaut
    return FunctionContext(is_method=True, class_name=parent_class)


def _decorator_name(dec: ast.AST) -> Optional[str]:
    """Retourne le nom simple d'un décorateur ('classmethod', etc.)."""
    if isinstance(dec, ast.Name):
        return dec.id
    if isinstance(dec, ast.Attribute):
        return dec.attr
    return None


# ============================================================================
# DÉTECTION DU PATTERN "GUARDS + CORPS"
# ============================================================================


def _is_docstring(node: ast.stmt) -> bool:
    """Détecte une docstring (Expr avec Str constant)."""
    return (
        isinstance(node, ast.Expr)
        and isinstance(node.value, ast.Constant)
        and isinstance(node.value.value, str)
    )


def _is_guard(node: ast.stmt) -> Optional[Guard]:
    """
    Détecte si un node est un "guard".

    Un guard = `if <cond>: return <val>` (return seul, sur une ligne).

    Accepte aussi :
        if <cond>:
            return <val>

    Refuse :
        if <cond>:
            return <val>
            stmt_after   ← pas un guard (plus d'un statement)

        if <cond>:
            x = 1
            return <val> ← pas un guard (setup dans le corps)

    Returns:
        Guard si c'est un guard valide, None sinon.
    """
    if not isinstance(node, ast.If):
        return None

    # Doit avoir un body d'UN SEUL statement
    if len(node.body) != 1:
        return None

    # Ce statement doit être un Return
    if not isinstance(node.body[0], ast.Return):
        return None

    # Refuser si le if a un `elif` ou `else` (pattern trop complexe)
    if node.orelse:
        return None

    return Guard(
        test_src=ast.unparse(node.test),
        return_src=ast.unparse(node.body[0].value) if node.body[0].value else "None",
        lineno=node.lineno,
    )


def _is_setup_statement(stmt: ast.stmt) -> bool:
    """
    Détecte un "setup statement" : une assignation simple ou
    un unpacking.

    Note (dette #29-bis) : on accepte les setups AVANT le 1er guard
    (nécessaire pour les helpers comme `_is_valid_check` qui commencent
    par `parts = ...`). MAIS on ne les absorbe PAS au milieu des guards,
    pour éviter de vider le body.

    En pratique, ce helper n'est utilisé QUE pour les statements
    AVANT le 1er guard (voir _detect_guard_block).
    """
    return isinstance(stmt, (ast.Assign, ast.AnnAssign))


def _detect_guard_block(
    body: list[ast.stmt],
) -> tuple[list[Guard], int]:
    """
    Détecte le bloc de guards consécutifs au début du body.
    ...
    """
    guards: list[Guard] = []
    consumed = 0

    for stmt in body:
        if _is_docstring(stmt) and not guards:
            consumed += 1
            continue

        guard = _is_guard(stmt)
        if guard is not None:
            guards.append(guard)
            consumed += 1
            continue

        # Setup uniquement AVANT le 1er guard
        if _is_setup_statement(stmt) and not guards:
            consumed += 1
            continue

        break

    return guards, consumed

# ============================================================================
# ANALYSE PRINCIPALE
# ============================================================================


def analyze_function(
    node: ast.FunctionDef | ast.AsyncFunctionDef,
    parent_class: Optional[str],
    max_rank: str,
) -> FunctionPattern:
    """
    Analyse une fonction pour déterminer si elle est splitable.

    Args:
        node: le node FunctionDef/AsyncFunctionDef
        parent_class: nom de la classe parente (None si top-level)
        max_rank: rang maximal accepté (A ou B)

    Returns:
        FunctionPattern avec is_splittable=True si le pattern est détecté.
    """
    context = _detect_context(node, parent_class)

    # Qualname
    if parent_class:
        qualname = f"{parent_class}.{node.name}"
    else:
        qualname = node.name

    # Complexité
    complexity = _count_complexity(node)
    rank = _rank_from_complexity(complexity)

    pattern = FunctionPattern(
        name=node.name,
        qualname=qualname,
        lineno=node.lineno,
        end_lineno=node.end_lineno or node.lineno,
        complexity=complexity,
        rank=rank,
        context=context,
    )

    # --- Check 1 : rang OK ? ---
    if rank <= max_rank:
        pattern.skip_reason = f"rank {rank} <= {max_rank} (pas complexe)"
        return pattern

    # --- Check 2 : il y a un body ? ---
    if not node.body:
        pattern.skip_reason = "corps vide"
        return pattern

    # --- Check 3 : détection des guards ---
    guards, consumed = _detect_guard_block(node.body)

    if len(guards) < _MIN_GUARDS:
        pattern.skip_reason = (
            f"seulement {len(guards)} guard(s), "
            f"minimum {_MIN_GUARDS}"
        )
        return pattern

    # --- Check 4 : assez de statements dans la phase 2 ? ---
    phase2_statements = node.body[consumed:]
    if len(phase2_statements) < _MIN_PHASE2_STATEMENTS:
        pattern.skip_reason = (
            f"phase 2 a {len(phase2_statements)} statement(s), "
            f"minimum {_MIN_PHASE2_STATEMENTS}"
        )
        return pattern

    # --- Pattern détecté : on peut splitter ---
    pattern.is_splittable = True
    pattern.guards = guards
    pattern.body_source = _statements_to_source(phase2_statements)

    return pattern


def _statements_to_source(statements: list[ast.stmt]) -> str:
    """
    Convertit une liste de statements en source Python.

    Utilise `ast.unparse` sur un Module temporaire pour
    conserver l'indentation relative.
    """
    if not statements:
        return ""
    module = ast.Module(body=statements, type_ignores=[])
    return ast.unparse(module)


# ============================================================================
# API PUBLIQUE
# ============================================================================


def detect_complex_functions(
    source: str,
    max_rank: str = "B",
) -> list[FunctionPattern]:
    """
    Analyse un fichier source et retourne les fonctions complexes.

    Seules les fonctions avec rank > max_rank sont retournées.
    Les patterns "guards + corps" ont is_splittable=True.

    Args:
        source: code source Python
        max_rank: rang maximal accepté (A ou B)

    Returns:
        Liste de FunctionPattern (ordre de déclaration).

    Raises:
        SyntaxError: si le code source n'est pas du Python valide.
    """
    tree = ast.parse(source)

    patterns: list[FunctionPattern] = []

    for node in ast.walk(tree):
        # Top-level functions et méthodes
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            parent_class = _find_parent_class(tree, node)
            pattern = analyze_function(node, parent_class, max_rank)
            if pattern.rank > max_rank:
                patterns.append(pattern)

    # Trier par ligne de déclaration
    patterns.sort(key=lambda p: p.lineno)
    return patterns


def _find_parent_class(
    tree: ast.Module,
    target: ast.FunctionDef | ast.AsyncFunctionDef,
) -> Optional[str]:
    """
    Trouve la classe parente d'une fonction, ou None si top-level.

    Parcourt récursivement l'AST pour localiser la fonction et
    identifier sa classe englobante immédiate.
    """
    for node in ast.walk(tree):
        if isinstance(node, ast.ClassDef):
            for child in node.body:
                if child is target:
                    return node.name
    return None


def normalize_ast(source: str) -> str | None:
    """
    Normalise l'AST d'un source Python via ast.parse + ast.unparse.

    Effets :
        - Retire les parenthèses superflues : return (True) → return True
        - Normalise l'indentation
        - Supprime les commentaires (⚠️)

    Returns:
        Le source normalisé, ou None si le source est invalide.
    """
    try:
        tree = ast.parse(source)
        return ast.unparse(tree)
    except SyntaxError:
        return None


__all__ = [
    "FunctionContext",
    "FunctionPattern",
    "Guard",
    "detect_complex_functions",
    "analyze_function",
    "normalize_ast",
]
