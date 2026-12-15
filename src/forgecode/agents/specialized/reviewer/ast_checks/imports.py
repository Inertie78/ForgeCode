# agents/specialized/reviewer/ast_checks/imports.py

"""Détection déterministe des imports manquants via AST.

Algorithme (inspiré du pattern ImportSentinelVisitor) :
    1. Parse le fichier avec ast.parse (stdlib, pas de dépendance)
    2. Parcourt l'AST avec une pile de scopes
    3. Collecte toutes les définitions (imports, def, class, assign,
       args, for/with/except targets, walrus, global/nonlocal)
    4. Vérifie chaque Name(ctx=Load) contre :
       - la pile de scopes (de l'intérieur vers l'extérieur)
       - les builtins Python
       - les noms spéciaux (__name__, __file__, ...)
    5. Renvoie les symboles non résolus

Anti-faux-positifs :
    - ``if TYPE_CHECKING:`` → imports valides (runtime ne les exécute pas)
    - ``importlib.import_module`` / ``__import__`` → fichier marqué
      "unverifiable", aucun missing_import remonté
    - fichier non-.py, fichier illisible, erreur de syntaxe → []
      (on ne bloque pas le pipeline pour un cas non vérifiable)
"""

from __future__ import annotations

import ast
import builtins
from pathlib import Path
from typing import Any


# Noms toujours disponibles au runtime (injectés par CPython)
_SPECIAL_NAMES: frozenset[str] = frozenset({
    "__name__", "__file__", "__doc__", "__package__",
    "__spec__", "__loader__", "__builtins__", "__path__",
    "__class__", "__dict__", "__module__", "__qualname__",
    "__annotations__",
})

# Builtins Python (récupérés dynamiquement pour suivre la version)
_BUILTIN_NAMES: frozenset[str] = frozenset(dir(builtins))

# Détection des usages d'import dynamique (rend le fichier unverifiable)
_DYNAMIC_IMPORT_CALLS: frozenset[str] = frozenset({
    "import_module",
    "__import__",
})


class _ScopeStack:
    """Pile de scopes pour la résolution de noms.

    Chaque scope est un set de noms définis. La résolution part
    du scope le plus interne et remonte jusqu'au module.
    """

    def __init__(self) -> None:
        self._stack: list[set[str]] = [set()]

    def push(self) -> None:
        self._stack.append(set())

    def pop(self) -> None:
        if len(self._stack) > 1:
            self._stack.pop()

    def add(self, name: str) -> None:
        self._stack[-1].add(name)

    def add_global(self, name: str) -> None:
        """Ajoute au scope module (pour les déclarations global)."""
        self._stack[0].add(name)

    def resolve(self, name: str) -> bool:
        """True si le nom est défini dans la pile ou builtin."""
        if name in _SPECIAL_NAMES or name in _BUILTIN_NAMES:
            return True
        return any(name in scope for scope in self._stack)


# pylint: disable=invalid-name,too-many-public-methods
#   - invalid-name : les méthodes ``visit_Xxx`` sont imposées par
#     l'API ``ast.NodeVisitor`` (noms CamelCase, non renommables).
#   - too-many-public-methods : une méthode ``visit_*`` par type
#     de nœud AST est la norme dans ce pattern ; le seuil de 20
#     ne tient pas compte du fait que ces méthodes sont des
#     callbacks appelés par ``generic_visit``, pas des méthodes
#     publiques au sens API.
class _ImportSentinelVisitor(ast.NodeVisitor):
    """Collecte les imports manquants d'un module Python."""

    def __init__(self, source_lines: list[str]) -> None:
        self._scopes = _ScopeStack()
        self._missing: list[dict[str, Any]] = []
        self._source_lines = source_lines
        self._dynamic_import_detected = False

    @property
    def missing(self) -> list[dict[str, Any]]:
        """Liste finale (dédupliquée, triée par ligne)."""
        seen: set[tuple[str, int]] = set()
        result: list[dict[str, Any]] = []
        for item in self._missing:
            key = (item["symbol"], item["line"])
            if key not in seen:
                seen.add(key)
                result.append(item)
        result.sort(key=lambda x: x["line"])
        return result

    @property
    def is_unverifiable(self) -> bool:
        """True si le fichier utilise un import dynamique."""
        return self._dynamic_import_detected

    # ------------------------------------------------------------------
    # Définitions
    # ------------------------------------------------------------------

    def visit_Import(self, node: ast.Import) -> None:
        for alias in node.names:
            # ``import os.path`` → définit ``os`` (pas ``path``)
            root = alias.name.split(".", 1)[0]
            self._scopes.add(alias.asname or root)
        self.generic_visit(node)

    def visit_ImportFrom(self, node: ast.ImportFrom) -> None:
        for alias in node.names:
            if alias.name == "*":
                # ``from x import *`` → on ne peut pas savoir,
                # on marque le fichier comme unverifiable
                self._dynamic_import_detected = True
                continue
            self._scopes.add(alias.asname or alias.name)
        self.generic_visit(node)

    def _handle_function_def(
        self,
        node: ast.FunctionDef | ast.AsyncFunctionDef,
    ) -> None:
        """Logique commune à FunctionDef et AsyncFunctionDef."""
        self._scopes.add(node.name)
        self._scopes.push()
        for arg in _all_args(node.args):
            self._scopes.add(arg.arg)
        self.generic_visit(node)
        self._scopes.pop()

    def visit_FunctionDef(self, node: ast.FunctionDef) -> None:
        self._handle_function_def(node)

    def visit_AsyncFunctionDef(self, node: ast.AsyncFunctionDef) -> None:
        self._handle_function_def(node)

    def visit_ClassDef(self, node: ast.ClassDef) -> None:
        self._scopes.add(node.name)
        self._scopes.push()
        self.generic_visit(node)
        self._scopes.pop()

    def visit_Lambda(self, node: ast.Lambda) -> None:
        self._scopes.push()
        for arg in _all_args(node.args):
            self._scopes.add(arg.arg)
        self.generic_visit(node)
        self._scopes.pop()

    def visit_Assign(self, node: ast.Assign) -> None:
        for target in node.targets:
            self._add_target(target)
        self.generic_visit(node)

    def visit_AnnAssign(self, node: ast.AnnAssign) -> None:
        self._add_target(node.target)
        self.generic_visit(node)

    def visit_AugAssign(self, node: ast.AugAssign) -> None:
        self._add_target(node.target)
        self.generic_visit(node)

    def _handle_for(
        self,
        node: ast.For | ast.AsyncFor,
    ) -> None:
        """Logique commune à For et AsyncFor."""
        self._add_target(node.target)
        self.generic_visit(node)

    def visit_For(self, node: ast.For) -> None:
        self._handle_for(node)

    def visit_AsyncFor(self, node: ast.AsyncFor) -> None:
        self._handle_for(node)

    def _handle_with(
        self,
        node: ast.With | ast.AsyncWith,
    ) -> None:
        """Logique commune à With et AsyncWith."""
        for item in node.items:
            if item.optional_vars is not None:
                self._add_target(item.optional_vars)
        self.generic_visit(node)

    def visit_With(self, node: ast.With) -> None:
        self._handle_with(node)

    def visit_AsyncWith(self, node: ast.AsyncWith) -> None:
        self._handle_with(node)

    def visit_ExceptHandler(self, node: ast.ExceptHandler) -> None:
        if node.name:
            self._scopes.add(node.name)
        self.generic_visit(node)

    def visit_NamedExpr(self, node: ast.NamedExpr) -> None:
        # ``(x := expr)`` définit x
        if isinstance(node.target, ast.Name):
            self._scopes.add(node.target.id)
        self.generic_visit(node)

    def visit_Global(self, node: ast.Global) -> None:
        for name in node.names:
            self._scopes.add_global(name)
        self.generic_visit(node)

    def visit_Nonlocal(self, node: ast.Nonlocal) -> None:
        for name in node.names:
            self._scopes.add(name)
        self.generic_visit(node)

    def visit_If(self, node: ast.If) -> None:
        # Détecte ``if TYPE_CHECKING:`` (imports valides pour le runtime)
        if _is_type_checking_condition(node.test):
            for stmt in node.body:
                self.visit(stmt)
        else:
            self.generic_visit(node)

    # ------------------------------------------------------------------
    # Usages
    # ------------------------------------------------------------------

    def visit_Name(self, node: ast.Name) -> None:
        if not isinstance(node.ctx, ast.Load):
            return
        if node.id in _SPECIAL_NAMES or node.id in _BUILTIN_NAMES:
            return
        if self._scopes.resolve(node.id):
            return
        self._missing.append({
            "symbol": node.id,
            "line": node.lineno,
        })

    def visit_Call(self, node: ast.Call) -> None:
        # Détecte importlib.import_module(...) ou __import__(...)
        func = node.func
        if isinstance(func, ast.Name) and func.id in _DYNAMIC_IMPORT_CALLS:
            self._dynamic_import_detected = True
        elif (
            isinstance(func, ast.Attribute)
            and func.attr in _DYNAMIC_IMPORT_CALLS
        ):
            self._dynamic_import_detected = True
        self.generic_visit(node)

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------

    def _add_target(self, target: ast.AST) -> None:
        """Extrait les noms d'une cible d'affectation."""
        if isinstance(target, ast.Name):
            self._scopes.add(target.id)
        elif isinstance(target, (ast.Tuple, ast.List)):
            for elt in target.elts:
                self._add_target(elt)
        elif isinstance(target, ast.Starred):
            self._add_target(target.value)
        # Attribute / Subscript : pas de définition de nom
        # (ex: ``obj.x = 1`` ne définit pas ``x``)
# pylint: enable=invalid-name,too-many-public-methods


def _all_args(args: ast.arguments) -> list[ast.arg]:
    """Retourne tous les arguments d'une fonction.

    Inclut posonly, args, kwonly, vararg et kwarg.
    """
    result: list[ast.arg] = []
    result.extend(args.posonlyargs)
    result.extend(args.args)
    if args.vararg:
        result.append(args.vararg)
    result.extend(args.kwonlyargs)
    if args.kwarg:
        result.append(args.kwarg)
    return result


def _is_type_checking_condition(test: ast.AST) -> bool:
    """Détecte ``if TYPE_CHECKING:`` (import typing.TYPE_CHECKING)."""
    if isinstance(test, ast.Name) and test.id == "TYPE_CHECKING":
        return True
    if (
        isinstance(test, ast.Attribute)
        and test.attr == "TYPE_CHECKING"
    ):
        return True
    return False


# =========================================================================
# API PUBLIQUE
# =========================================================================


def check_missing_imports(file_path: str) -> list[dict[str, Any]]:
    """Retourne les imports manquants d'un fichier Python.

    Args:
        file_path: Chemin absolu ou relatif du fichier à analyser.

    Returns:
        Liste de ``{"symbol": str, "line": int}`` pour chaque nom
        non résolu. Liste vide si :
          - le fichier n'existe pas / n'est pas lisible
          - ce n'est pas un fichier .py
          - le fichier a une erreur de syntaxe
          - le fichier utilise un import dynamique (unverifiable)
          - tous les noms sont résolus
    """
    path = Path(file_path)
    if not path.is_file():
        return []
    if path.suffix != ".py":
        return []

    try:
        source = path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return []

    try:
        tree = ast.parse(source, filename=str(path))
    except SyntaxError:
        # Ne pas bloquer le pipeline sur un fichier cassé
        # (le LLM / l'evaluator détecteront l'erreur de syntaxe)
        return []

    visitor = _ImportSentinelVisitor(source.splitlines())
    visitor.visit(tree)

    if visitor.is_unverifiable:
        return []

    return visitor.missing


__all__ = ["check_missing_imports"]
