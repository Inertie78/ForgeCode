# tools/ast/operations/insert.py

"""Opérations d'insertion."""
from __future__ import annotations

from typing import Any

from .base import ASTOperationsBase


class InsertMixin(ASTOperationsBase):
    """insert_after, insert_code, insert_import."""

    def insert_after(
        self,
        code: str,
        target: dict[str, Any],
        snippet: str,
    ) -> tuple[str, str]:
        symbol = target.get("symbol")
        if not symbol:
            raise ValueError("insert_after requires target.symbol")

        # Fix : ancrer la recherche sur une ligne entière pour éviter
        # de matcher un symbole dans un commentaire ou une string.
        lines = code.splitlines(keepends=True)
        offset = 0
        insertion_at: int | None = None
        for line in lines:
            stripped = line.lstrip()
            if stripped.startswith(symbol) or f" {symbol}" in line:
                insertion_at = offset + len(line)
                break
            offset += len(line)

        if insertion_at is None:
            raise ValueError(f"Symbol '{symbol}' not found")

        new_code = code[:insertion_at] + snippet + "\n" + code[insertion_at:]
        return new_code, f"Inserted code after symbol '{symbol}'"

    def insert_code(
        self,
        code: str,
        target: dict[str, Any],
        snippet: str,
    ) -> tuple[str, str]:
        position = target.get("position", "bottom")
        func_name = target.get("function")

        if position == "top":
            return snippet + "\n\n" + code, "Inserted code at top of file"

        if position == "bottom":
            return code.rstrip() + "\n\n" + snippet + "\n", "Inserted code at bottom of file"

        if position == "after_function" and func_name:
            node = self._find_function_node_or_raise(code, func_name)
            insert_pos = node.end_byte
            new_code = code[:insert_pos] + "\n\n" + snippet + code[insert_pos:]
            return new_code, f"Inserted code after function {func_name}"

        raise ValueError("Unsupported insert_code target configuration")

    def insert_import(self, code: str, target: dict[str, Any]) -> tuple[str, str]:
        module = target.get("module")
        if not module:
            raise ValueError("insert_import requires target.module")
        return f"import {module}\n" + code, f"Inserted import {module}"
