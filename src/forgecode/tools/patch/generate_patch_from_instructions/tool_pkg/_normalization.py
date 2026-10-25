# tools/patch/generate_patch_from_instructions/tool_pkg/_normalization.py

"""Normalization of LLM output (format-agnostic).

Wraps ``normalizer.normalize_output`` with logging and error handling.
"""

from __future__ import annotations

from forgecode.core.logger import LoggerManager
from forgecode.tools.base_tool import ToolResult

from ..errors import error_result
from ..normalizer import normalize_output
from ..result_builder import is_fragment

logger = LoggerManager.get_logger(__name__)


def normalize_or_fail(
    raw_output: str,
    old_code: str,
) -> str | ToolResult:
    """Normalize LLM output to a full file.

    Args:
        raw_output: Raw LLM output.
        old_code: Original file content.

    Returns:
        Normalized full file (str), or ToolResult error.
    """
    normalization = normalize_output(raw_output, old_code)

    if not normalization.success:
        logger.warning(
            "⚠️ [GeneratePatch] Normalization failed (format=%s): %s",
            normalization.format.value,
            normalization.error,
        )
        return error_result(
            f"Normalization failed (format={normalization.format.value}): "
            f"{normalization.error}"
        )

    new_code = normalization.new_code or ""
    logger.info(
        "🔍 [GeneratePatch] Normalized output: format=%s, "
        "new_code=%d chars, old_code=%d chars",
        normalization.format.value,
        len(new_code),
        len(old_code),
    )

    # A fragment (e.g. 60 chars vs 879 chars) is NOT a success:
    # we surface it as an error so that generate_code() triggers
    # the reinforced / full-file fallback attempts.
    if is_fragment(new_code, old_code):
        logger.warning(
            "⚠️ [GeneratePatch] Normalized output is a fragment "
            "(%d chars vs %d chars) — will retry",
            len(new_code),
            len(old_code),
        )
        return error_result(
            f"Normalized output is a fragment "
            f"({len(new_code)} chars vs {len(old_code)} chars)."
        )

    return new_code


__all__ = ["normalize_or_fail"]
