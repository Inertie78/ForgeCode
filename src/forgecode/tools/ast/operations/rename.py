# tools/ast/operations/rename.py

"""Opérations de renommage."""
from __future__ import annotations

from typing import Any

from .base import ASTOperationsBase


class RenameMixin(ASTOperationsBase):
    """rename_symbol, rename_function."""

    def rename_symbol(self, code: str, target: dict[str, Any]) -> tuple[str, str]:
        old = target.get("symbol")
        new = target.get("new_name")
        if not old or not new:
            raise ValueError("rename_symbol requires target.symbol and target.new_name")
        return (
            self.editor.replace_identifier(code, old, new),
            f"Renamed symbol {old} -> {new}",
        )

    def rename_function(self, code: str, target: dict[str, Any]) -> tuple[str, str]:
        old = target.get("function") or target.get("name")
        new = target.get("new_name")
        if not old or not new:
            raise ValueError(
                "rename_function requires target.function/name and target.new_name"
            )
        return (
            self.editor.replace_identifier(code, old, new),
            f"Renamed function {old} -> {new}",
        )
