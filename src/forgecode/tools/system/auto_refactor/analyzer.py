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

Périmètre v2 (dette #29-bis) :
    - Pattern "régions" en fallback : découpe les fonctions avec
      setups interleaved entre guards en plusieurs régions
    - Chaque région est extraite dans un helper `_check_N`
    - Dette #29-ter : les régions dépendantes (utilisant un nom défini
      dans une région antérieure) ne sont pas supportées pour l'instant
"""

from __future__ import annotations

import ast
import builtins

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

# Seuils pattern "régions" (fallback #29-bis)
_MIN_REGIONS = 2
_MIN_TOTAL_GUARDS_REGIONS = 3
# Nombre max de guards par région.
# 2 = garantit cc <= 5 (rank A) même avec des guards contenant
# des BoolOp (and/or) : 1 base + 2 guards + 2 boolops = 5.
# Avec 3 guards + 3 boolops, on dépasserait rank A (cc=7).
# Documenté dette #29-ter (découpage optimal par cc).
_MAX_GUARDS_PER_REGION = 2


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
class Region:
    """
    Une région extraite d'une fonction complexe (dette #29-bis).

    Une région = un setup optionnel + un groupe de guards consécutifs.
    Utilisée comme fallback quand le pattern "guards consécutifs"
    échoue (ex: setups interleaved entre guards).

    Attributs :
        setup_source : setup propre à cette région (source Python)
        guards       : guards de la région
        inherited_setups : setups des régions antérieures que cette
            région utilise (à recalculer dans le helper). Format :
            liste de sources Python, une par setup hérité.
    """

    setup_source: str = ""
    guards: list[Guard] = field(default_factory=list)
    inherited_setups: list[str] = field(default_factory=list)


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

    # Pattern "régions" (fallback #29-bis)
    regions: list[Region] = field(default_factory=list)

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

    En pratique, ce helper est utilisé à deux endroits :
        - _detect_guard_block : uniquement AVANT le 1er guard
        - _detect_regions : à chaque début de région
    """
    return isinstance(stmt, (ast.Assign, ast.AnnAssign))


def _detect_guard_block(
    body: list[ast.stmt],
) -> tuple[list[Guard], int]:
    """
    Détecte le bloc de guards consécutifs au début du body.

    Algorithme :
        1. Sauter les docstrings en tête.
        2. Accepter UN setup optionnel avant le 1er guard.
        3. Accepter les guards consécutifs.
        4. S'arrêter au 1er non-guard après le 1er guard.

    Returns:
        (guards, consumed) — consumed = nombre de statements consommés
        depuis le début du body.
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
# PATTERN "RÉGIONS" (dette #29-bis)
# ============================================================================


def _extract_free_names(node: ast.AST) -> set[str]:
    """
    Retourne les noms libres (utilisés mais non définis) dans un node.

    Exclut les builtins Python (len, str, isinstance, etc.) qui sont
    toujours disponibles sans import.
    """
    stored: set[str] = set()
    loaded: set[str] = set()

    for child in ast.walk(node):
        if isinstance(child, ast.Name):
            if isinstance(child.ctx, ast.Store):
                stored.add(child.id)
            elif isinstance(child.ctx, ast.Load):
                loaded.add(child.id)

    # Retirer les builtins (len, str, isinstance, etc.)
    builtins_names = set(dir(builtins))
    return (loaded - stored) - builtins_names


def _extract_bound_names(node: ast.AST) -> set[str]:
    """Retourne les noms définis (Store) dans un node."""
    bound: set[str] = set()
    for child in ast.walk(node):
        if isinstance(child, ast.Name) and isinstance(child.ctx, ast.Store):
            bound.add(child.id)
    return bound


def _is_self_contained(
    setup: ast.stmt | None,
    guards: list[Guard],
    previously_bound: set[str],
) -> bool:
    """
    Vérifie qu'une région est self-contained.

    Une région est self-contained si tous les noms qu'elle utilise
    sont :
        - définis dans son setup
        - `self` / `cls`
        - des builtins Python
        - OU déjà liés par une région antérieure (previously_bound)

    Note dette #29-ter : accepter previously_bound signifie que les
    régions dépendantes sont autorisées, mais le rendu devra recalculer
    les variables nécessaires dans chaque helper. À traiter plus tard.
    """
    bound_in_region: set[str] = set()
    if setup is not None:
        bound_in_region |= _extract_bound_names(setup)

    known = (
        bound_in_region
        | previously_bound
        | {"self", "cls"}
        | set(dir(builtins))
    )

    for g in guards:
        try:
            test_ast = ast.parse(g.test_src, mode="eval").body
        except SyntaxError:
            return False
        used = _extract_free_names(test_ast)
        if not used <= known:
            return False

    return True

def _detect_inherited_setups(
    setup_node: ast.stmt | None,
    guards: list[Guard],
    own_bound: set[str],
    previously_bound_map: dict[str, str],
) -> list[str]:
    """
    Retourne la liste des setups hérités dont les noms sont utilisés
    par le setup propre ET/OU les guards, mais non définis localement.

    La propagation est TRANSITIVE : si un setup hérité utilise
    lui-même un nom défini dans une région encore plus ancienne,
    ce dernier est aussi inclus.

    Args:
        setup_node: setup propre de la région (peut être None)
        guards: guards de la région
        own_bound: noms définis dans le setup propre
        previously_bound_map: mapping nom → source du setup qui l'a défini

    Returns:
        Liste de sources Python de setups hérités, dans l'ordre
        d'apparition originale (le plus ancien en premier).
    """
    # 1. Noms utilisés par les guards
    used_names: set[str] = set()
    for g in guards:
        try:
            test_ast = ast.parse(g.test_src, mode="eval").body
        except SyntaxError:
            continue
        used_names |= _extract_free_names(test_ast)

    # 2. Noms utilisés par le setup propre (s'il existe)
    if setup_node is not None:
        used_names |= _extract_free_names(setup_node)

    # 3. Calculer les noms manquants (utilisés mais pas définis localement)
    protected = own_bound | {"self", "cls"} | set(dir(builtins))
    missing = used_names - protected

    # 4. Résoudre récursivement (transitivité) :
    #    pour chaque nom manquant, on prend le setup qui le définit,
    #    puis on regarde si ce setup utilise lui-même des noms manquants.
    inherited_sources: list[str] = []
    seen_sources: set[str] = set()
    visited_names: set[str] = set()

    def _resolve(name: str) -> None:
        if name in visited_names:
            return
        visited_names.add(name)

        source = previously_bound_map.get(name)
        if source is None or source in seen_sources:
            return

        seen_sources.add(source)
        # Le setup hérité lui-même peut utiliser des noms à hériter
        try:
            source_ast = ast.parse(source).body[0]
            source_used = _extract_free_names(source_ast)
            source_bound = _extract_bound_names(source_ast)
        except (SyntaxError, IndexError):
            source_used = set()
            source_bound = set()

        # Récursion : d'abord les dépendances, puis ce setup
        for dep_name in source_used - source_bound - {"self", "cls"} - set(dir(builtins)):
            _resolve(dep_name)

        # Ajouter CE setup après ses dépendances
        if source not in inherited_sources:
            inherited_sources.append(source)

    for name in missing:
        _resolve(name)

    return inherited_sources

def _detect_regions( # pylint: disable=too-many-branches
    body: list[ast.stmt],
) -> tuple[list[Region], int]:
    """
    Détecte des régions (setup + guards) dans le body.

    Contrairement à `_detect_guard_block`, on n'exige PAS que les guards
    soient strictement consécutifs au début. On accepte les setups
    interleaved, à condition que chaque région soit self-contained
    (voir `_is_self_contained`).

    Les setups des régions antérieures utilisés par une région sont
    enregistrés dans `region.inherited_setups` pour permettre au
    splitter de les recalculer dans chaque helper (dette #29-ter).

    Returns:
        (regions, consumed) — consumed = nombre de statements consommés.
    """
    regions: list[Region] = []
    consumed = 0
    previously_bound: set[str] = set()
    # Mapping nom → source du setup qui l'a défini (pour héritage)
    previously_bound_map: dict[str, str] = {}

    # Sauter les docstrings en tête
    while consumed < len(body) and _is_docstring(body[consumed]):
        consumed += 1

    while consumed < len(body):
        # --- Setup(s) optionnel(s) ---
        setup_node: ast.stmt | None = None
        setup_source = ""
        if _is_setup_statement(body[consumed]):
            setup_node = body[consumed]
            setup_source = ast.unparse(setup_node)
            consumed += 1

        # --- Guards consécutifs (avec limite) ---
        guards: list[Guard] = []
        while consumed < len(body):
            if len(guards) >= _MAX_GUARDS_PER_REGION:
                break
            g = _is_guard(body[consumed])
            if g is None:
                break
            guards.append(g)
            consumed += 1

        if not guards:
            if setup_node is not None:
                consumed -= 1
            break

        # --- Vérifier self-containment ---
        if not _is_self_contained(setup_node, guards, previously_bound):
            if setup_node is not None:
                consumed -= 1
            break

        # --- Détecter les setups hérités (#29-ter) ---
        own_bound: set[str] = set()
        if setup_node is not None:
            own_bound = _extract_bound_names(setup_node)

        inherited = _detect_inherited_setups(
            setup_node, guards, own_bound, previously_bound_map,
        )

        # --- Enregistrer la région ---
        region = Region(
            setup_source=setup_source,
            guards=guards,
            inherited_setups=inherited,
        )
        regions.append(region)

        # Mettre à jour les noms liés (set + map)
        if setup_node is not None:
            bound_names = _extract_bound_names(setup_node)
            previously_bound |= bound_names
            for name in bound_names:
                previously_bound_map[name] = setup_source

        # Sauter les docstrings résiduelles
        while consumed < len(body) and _is_docstring(body[consumed]):
            consumed += 1

    return regions, consumed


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

    # --- Check 3 : détection des guards consécutifs ---
    guards, consumed = _detect_guard_block(node.body)

    if len(guards) < _MIN_GUARDS:
        # Fallback : pattern "régions" (#29-bis)
        regions, consumed_r = _detect_regions(node.body)
        total_guards = sum(len(r.guards) for r in regions)

        if (
            len(regions) < _MIN_REGIONS
            or total_guards < _MIN_TOTAL_GUARDS_REGIONS
        ):
            pattern.skip_reason = (
                f"seulement {len(guards)} guard(s) consécutifs, "
                f"et pattern régions insuffisant "
                f"({len(regions)} région(s), {total_guards} guard(s))"
            )
            return pattern

        # Pattern régions détecté → on peut splitter
        pattern.is_splittable = True
        pattern.regions = regions
        # Le corps = ce qui reste après les régions
        phase2 = node.body[consumed_r:]
        pattern.body_source = _statements_to_source(phase2)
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
    "Region",
    "detect_complex_functions",
    "analyze_function",
    "normalize_ast",
]
