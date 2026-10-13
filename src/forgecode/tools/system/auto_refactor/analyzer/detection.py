# tools/system/auto_refactor/analyzer/detection.py

"""API publique : analyse d'un fichier source."""

from __future__ import annotations

import ast
from typing import Optional

from .complexity import _count_complexity, _rank_from_complexity
from .constants import (
    _MIN_GUARDS,
    _MIN_PHASE2_STATEMENTS,
    _MIN_REGIONS,
    _MIN_TOTAL_GUARDS_REGIONS,
)
from .context import _detect_context
from .guards import _detect_guard_block
from .models import FunctionPattern
from .regions import _detect_regions


def _statements_to_source(statements: list[ast.stmt]) -> str:
    """Convertit une liste de statements en source Python."""
    if not statements:
        return ""
    module = ast.Module(body=statements, type_ignores=[])
    return ast.unparse(module)


def _try_region_pattern(
    node: ast.FunctionDef | ast.AsyncFunctionDef,
    pattern: FunctionPattern,
    guard_count: int,
) -> None:
    """
    Essaie le fallback "régions" quand le pattern guards échoue.

    Modifie `pattern` in-place.
    """
    regions, consumed_r = _detect_regions(node.body)
    total_guards = sum(len(r.guards) for r in regions)

    if (
        len(regions) < _MIN_REGIONS
        or total_guards < _MIN_TOTAL_GUARDS_REGIONS
    ):
        pattern.skip_reason = (
            f"seulement {guard_count} guard(s) consécutifs, "
            f"et pattern régions insuffisant "
            f"({len(regions)} région(s), {total_guards} guard(s))"
        )
        return

    pattern.is_splittable = True
    pattern.regions = regions
    phase2 = node.body[consumed_r:]
    pattern.body_source = _statements_to_source(phase2)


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

    if parent_class:
        qualname = f"{parent_class}.{node.name}"
    else:
        qualname = node.name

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

    # Check 1 : rang OK ?
    if rank <= max_rank:
        pattern.skip_reason = f"rank {rank} <= {max_rank} (pas complexe)"
        return pattern

    # Check 2 : body non vide ?
    if not node.body:
        pattern.skip_reason = "corps vide"
        return pattern

    # Check 3 : guards consécutifs ?
    guards, consumed = _detect_guard_block(node.body)

    if len(guards) < _MIN_GUARDS:
        _try_region_pattern(node, pattern, len(guards))
        return pattern

    # Check 4 : assez de statements dans la phase 2 ?
    phase2_statements = node.body[consumed:]
    if len(phase2_statements) < _MIN_PHASE2_STATEMENTS:
        pattern.skip_reason = (
            f"phase 2 a {len(phase2_statements)} statement(s), "
            f"minimum {_MIN_PHASE2_STATEMENTS}"
        )
        return pattern

    pattern.is_splittable = True
    pattern.guards = guards
    pattern.body_source = _statements_to_source(phase2_statements)

    return pattern


def _find_parent_class(
    tree: ast.Module,
    target: ast.FunctionDef | ast.AsyncFunctionDef,
) -> Optional[str]:
    """Trouve la classe parente d'une fonction, ou None si top-level."""
    for node in ast.walk(tree):
        if isinstance(node, ast.ClassDef):
            for child in node.body:
                if child is target:
                    return node.name
    return None


def detect_complex_functions(
    source: str,
    max_rank: str = "B",
) -> list[FunctionPattern]:
    """
    Analyse un fichier source et retourne les fonctions complexes.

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
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            parent_class = _find_parent_class(tree, node)
            pattern = analyze_function(node, parent_class, max_rank)
            if pattern.rank > max_rank:
                patterns.append(pattern)

    patterns.sort(key=lambda p: p.lineno)
    return patterns


def normalize_ast(source: str) -> str | None:
    """
    Normalise l'AST d'un source Python via ast.parse + ast.unparse.

    Returns:
        Le source normalisé, ou None si le source est invalide.
    """
    try:
        tree = ast.parse(source)
        return ast.unparse(tree)
    except SyntaxError:
        return None
