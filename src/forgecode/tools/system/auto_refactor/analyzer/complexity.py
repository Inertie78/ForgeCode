# tools/system/auto_refactor/analyzer/complexity.py

"""Calcul de la complexité cyclomatique."""

from __future__ import annotations

import ast

from .constants import _RANK_THRESHOLDS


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
            complexity += len(child.values) - 1

    return complexity
