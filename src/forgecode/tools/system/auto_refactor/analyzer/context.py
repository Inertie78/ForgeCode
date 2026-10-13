# tools/system/auto_refactor/analyzer/context.py

"""Détection du contexte (classe, décorateurs)."""

from __future__ import annotations

import ast
from typing import Optional

from .models import FunctionContext


def _decorator_name(dec: ast.AST) -> Optional[str]:
    """Retourne le nom simple d'un décorateur ('classmethod', etc.)."""
    if isinstance(dec, ast.Name):
        return dec.id
    if isinstance(dec, ast.Attribute):
        return dec.attr
    return None


def _detect_context(
    node: ast.FunctionDef | ast.AsyncFunctionDef,
    parent_class: Optional[str],
) -> FunctionContext:
    """Détecte le contexte de la fonction."""
    if parent_class is None:
        return FunctionContext()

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

    return FunctionContext(is_method=True, class_name=parent_class)
