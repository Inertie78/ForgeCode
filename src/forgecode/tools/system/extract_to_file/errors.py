# tools/system/extract_to_file/errors.py

"""Helpers d'erreur du tool extract_to_file."""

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
    """Construit un ToolResult de succès pour une extraction."""
    return ToolResult(
        success=True,
        output=content,
        error=None,
        metadata=metadata,
    )


__all__ = ["error_result", "success_result"]
