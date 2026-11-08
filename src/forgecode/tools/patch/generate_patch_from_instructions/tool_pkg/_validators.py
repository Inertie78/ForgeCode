# tools/patch/generate_patch_from_instructions/tool_pkg/_validators.py

"""Validators for generate_patch_from_instructions.

Responsibilities:
    - Validate input (path, instructions).
    - Resolve and validate the file path (sandbox escape check).
    - Read the file from disk.
"""

from __future__ import annotations

import asyncio
from pathlib import Path
from typing import Any

from forgecode.core.async_io import async_read_text
from forgecode.tools.base_tool import ToolResult

from ..errors import error_result


def validate_input(
    path: str,
    instructions: str,
) -> ToolResult | None:
    """Validate basic input (non-empty path/instructions).

    Args:
        path: File path.
        instructions: Natural language instructions.

    Returns:
        ToolResult error if invalid, None otherwise.
    """
    if not path or not path.strip():
        return error_result("Path cannot be empty.")
    if not instructions or not instructions.strip():
        return error_result("Instructions cannot be empty.")
    return None


def resolve_path(
    path: str,
    sandbox: Any,
) -> str | ToolResult:
    """Resolve ``path`` in the sandbox and validate it doesn't escape.

    Args:
        path: Relative path.
        sandbox: Sandbox instance (must have ``resolve`` and ``root``).

    Returns:
        Resolved absolute path (str), or ToolResult error.
    """
    if not isinstance(path, str) or not path.strip():
        return error_result(
            "Path cannot be empty.",
            metadata={"path": path},
        )

    if sandbox is None:
        return error_result(
            "generate_patch_from_instructions: sandbox is not initialized.",
            metadata={"path": path},
        )

    try:
        resolved = sandbox.resolve(path)
    except Exception as exc:  # noqa: BLE001
        return error_result(
            f"Invalid sandbox path: {exc}",
            metadata={"path": path},
        )

    try:
        resolved_path = Path(resolved).resolve()
        sandbox_root = Path(sandbox.root).resolve()
        resolved_path.relative_to(sandbox_root)
    except (OSError, ValueError, AttributeError) as exc:
        return error_result(
            f"Path escapes sandbox: {exc}",
            metadata={"path": path},
        )

    return str(resolved_path)


async def read_file(
    target_path: str,
    path: str,
) -> str | ToolResult:
    """Read ``target_path`` as UTF-8 text.

    Uses a dedicated thread pool + hard timeout (see
    :mod:`forgecode.core.async_io`). Never hangs on a stuck filesystem.

    Args:
        target_path: Absolute path to read.
        path: Original relative path (for error messages).

    Returns:
        File content (str), or ToolResult error.
    """
    try:
        target = Path(target_path)

        if not target.exists():
            return error_result(
                f"File not found: {path}",
                metadata={"path": path},
            )

        if not target.is_file():
            return error_result(
                f"Path is not a file: {path}",
                metadata={"path": path},
            )

        return await async_read_text(target)

    except asyncio.TimeoutError:
        return error_result(
            f"Read timed out: {path}",
            metadata={"path": path},
        )
    except UnicodeDecodeError as exc:
        return error_result(
            f"File is not valid UTF-8: {exc}",
            metadata={"path": path},
        )
    except OSError as exc:
        return error_result(
            f"Failed to read file: {exc}",
            metadata={"path": path},
        )


__all__ = ["read_file", "resolve_path", "validate_input"]
