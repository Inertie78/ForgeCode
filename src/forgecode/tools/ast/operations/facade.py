# tools/ast/operations/facade.py

"""Façade unique : agrège tous les mixins."""
from __future__ import annotations

from .delete import DeleteMixin
from .insert import InsertMixin
from .rename import RenameMixin
from .replace import ReplaceMixin


class ASTOperations(
    RenameMixin,
    DeleteMixin,
    InsertMixin,
    ReplaceMixin,
):
    """Opérations AST de haut niveau (façade compatible)."""


__all__ = ["ASTOperations"]
