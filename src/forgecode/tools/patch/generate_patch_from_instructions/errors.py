# tools/patch/generate_patch_from_instructions/errors.py

from __future__ import annotations

from typing import Any

from forgecode.tools.base_tool import ToolResult


def error_result(
    message: str,
    metadata: dict[str, Any] | None = None,
) -> ToolResult:
    """Construit un ToolResult d'erreur."""
    return ToolResult(
        success=False,
        output=None,
        error=message,
        metadata=metadata or {},
    )
