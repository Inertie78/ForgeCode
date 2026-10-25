# tools/patch/generate_patch_from_instructions/tool_pkg/_result.py

"""Result helpers for generate_patch_from_instructions."""

from __future__ import annotations

import hashlib

from forgecode.tools.base_tool import ToolResult


def already_correct_result(
    path: str,
    language: str,
    old_code: str,
) -> ToolResult:
    """Return a success result indicating no change was needed.

    Args:
        path: File path.
        language: Programming language.
        old_code: Current file content.

    Returns:
        ToolResult with ``skipped=True`` and matching hashes.
    """
    source_hash = hashlib.sha256(old_code.encode("utf-8")).hexdigest()
    return ToolResult(
        success=True,
        output=None,
        error=None,
        metadata={
            "path": path,
            "language": language,
            "changed": False,
            "patch": None,
            "source_hash": source_hash,
            "target_hash": source_hash,
            "source_length": len(old_code),
            "target_length": len(old_code),
            "skipped": True,
            "reason": "Code already satisfies instructions",
        },
    )


__all__ = ["already_correct_result"]
