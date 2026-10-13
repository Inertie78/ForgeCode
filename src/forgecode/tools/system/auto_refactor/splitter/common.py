# tools/system/auto_refactor/splitter/common.py

"""Helpers partagés pour la génération de code refactoré."""

from __future__ import annotations

import ast
import builtins
from typing import Any

from ..analyzer import FunctionPattern


# Indentation Python standard
INDENT = "    "


# ============================================================================
# DÉTECTION D'INDENTATION
# ============================================================================


def detect_indentation(source: str, lineno: int) -> str | None:
    """
    Détecte l'indentation de la ligne `lineno` (1-based).

    Returns:
        La string d'indentation (espaces), ou None si introuvable.
    """
    lines = source.splitlines()
    if lineno < 1 or lineno > len(lines):
        return None

    line = lines[lineno - 1]
    stripped = line.lstrip()
    return line[: len(line) - len(stripped)]


# ============================================================================
# NOM DU HELPER
# ============================================================================


def build_helper_name(pattern: FunctionPattern) -> str:
    """
    Construit le nom du helper.

    Règle :
        - Si retour booléen → "_<nom>_check"
        - Sinon → "_<nom>_impl"
    """
    suffix = "check" if is_bool_function(pattern) else "impl"
    return f"_{pattern.name}_{suffix}"


def is_bool_function(pattern: FunctionPattern) -> bool:
    """
    Détermine si la fonction retourne un booléen.

    Heuristique v1 : regarde le dernier statement de body_source.
    """
    body = pattern.body_source.strip()
    if not body:
        return False

    lines = [ln.strip() for ln in body.splitlines() if ln.strip()]
    if not lines:
        return False
    last = lines[-1]

    if last in ("return True", "return False"):
        return True

    if last.startswith("return ") and (
        "all(" in last or "any(" in last
    ):
        return True

    return False


# ============================================================================
# EXTRACTION DE NOMS (AST)
# ============================================================================


def extract_param_names(setup_source: str) -> set[str]:
    """
    Extrait les noms liés (Store) par un setup source.

    Ex:
        "parts = self.email.split('@')"  → {"parts"}
        "local, domain = parts"          → {"local", "domain"}
        "x = y = 0"                      → {"x", "y"}
    """
    try:
        node = ast.parse(setup_source).body[0]
    except (SyntaxError, IndexError):
        return set()

    bound: set[str] = set()
    for child in ast.walk(node):
        if isinstance(child, ast.Name) and isinstance(child.ctx, ast.Store):
            bound.add(child.id)
    return bound


def extract_param_names_ordered(setup_source: str) -> list[str]:
    """Comme extract_param_names mais retourne une liste ordonnée."""
    try:
        node = ast.parse(setup_source).body[0]
    except (SyntaxError, IndexError):
        return []

    bound: list[str] = []
    for child in ast.walk(node):
        if isinstance(child, ast.Name) and isinstance(child.ctx, ast.Store):
            if child.id not in bound:
                bound.append(child.id)
    return bound


def extract_used_names(source: str) -> set[str]:
    """
    Extrait les noms utilisés (Load) dans un source Python.
    Exclut les builtins.
    """
    if not source:
        return set()
    try:
        node = ast.parse(source)
    except SyntaxError:
        return set()

    loaded: set[str] = set()
    for child in ast.walk(node):
        if isinstance(child, ast.Name) and isinstance(child.ctx, ast.Load):
            loaded.add(child.id)

    return loaded - set(dir(builtins))


def region_used_names(
    region: Any,
    setup_removed: bool = False,
) -> set[str]:
    """
    Noms utilisés par une région (guards + setup propre).

    Args:
        region: la région à analyser.
        setup_removed: si True, le setup propre a été REMONTÉ dans
            la fonction principale → on l'exclut du calcul des noms
            utilisés (il n'apparaît plus dans le corps du helper).

    Returns:
        Ensemble des noms Load (hors builtins).
    """
    used: set[str] = set()
    for guard in region.guards:
        try:
            node = ast.parse(guard.test_src, mode="eval").body
        except SyntaxError:
            continue
        for child in ast.walk(node):
            if isinstance(child, ast.Name) and isinstance(
                child.ctx, ast.Load
            ):
                used.add(child.id)

    # Le setup propre ne compte que s'il reste dans le helper
    if region.setup_source and not setup_removed:
        used |= extract_used_names(region.setup_source)

    return used - set(dir(builtins))
