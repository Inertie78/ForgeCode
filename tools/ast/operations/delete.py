# tools/ast/operations/delete.py

"""Opérations de suppression."""
from __future__ import annotations

from typing import Any

from .base import ASTOperationsBase


class DeleteMixin(ASTOperationsBase):
    """delete_function, remove_import."""

    def delete_function(self, code: str, target: dict[str, Any]) -> tuple[str, str]:
        name = target.get("function") or target.get("name")
        if not name:
            raise ValueError("delete_function requires target.function or target.name")

        node = self._find_function_node_or_raise(code, name)
        new_code = code[: node.start_byte] + code[node.end_byte:]
        return new_code, f"Deleted function {name}"

    def remove_import(self, code: str, target: dict[str, Any]) -> tuple[str, str]:
        module = target.get("module")
        if not module:
            raise ValueError("remove_import requires target.module")

        prefix = f"import {module}"
        new_lines = [
            line for line in code.splitlines()
            if not line.strip().startswith(prefix)
        ]
        return "\n".join(new_lines), f"Removed import {module}"
