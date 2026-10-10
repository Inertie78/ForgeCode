# tools/system/auto_refactor/errors.py

"""Helpers d'erreur du tool auto_refactor."""

from __future__ import annotations

from typing import Any

from forgecode.tools.base_tool import ToolResult


def error_result(
    message: str,
    metadata: dict[str, Any] | None = None,
) -> ToolResult:
    """Construit un ToolResult d'erreur uniforme."""
    return ToolResult(
        success=False,
        output=None,
        error=message,
        metadata=metadata or {},
    )


def success_result(
    content: str,
    metadata: dict[str, Any],
) -> ToolResult:
    """Construit un ToolResult de succès."""
    return ToolResult(
        success=True,
        output=content,
        error=None,
        metadata=metadata,
    )


__all__ = ["error_result", "success_result"]
