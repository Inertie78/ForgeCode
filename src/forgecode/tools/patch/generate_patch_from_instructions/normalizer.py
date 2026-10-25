# tools/patch/generate_patch_from_instructions/normalizer.py

"""Normalize an LLM output to a full file, regardless of format.

This is the central component of the format-agnostic approach.
It takes any LLM output (full file, unified diff, fragment) and
returns a normalized full file (``new_code``).

Design:
    - Single entry point: ``normalize_output``.
    - Returns a ``NormalizationResult`` with success/failure info.
    - Never raises: failures are captured in the result.
    - The detected format is exposed for observability.

Flow:
    ┌──────────────────┐
    │  LLM output      │
    └────────┬─────────┘
             │
             ▼
    ┌──────────────────┐
    │  detect_format   │
    └────────┬─────────┘
             │
    ┌────────┼────────┐
    │        │        │
    ▼        ▼        ▼
  FULL    DIFF    FRAGMENT
    │        │        │
    │        ▼        ▼
    │   apply_diff  apply_fragment
    │        │        │
    └────────┴────────┘
             │
             ▼
    ┌──────────────────┐
    │  new_code (full) │
    └──────────────────┘
"""

from __future__ import annotations

from dataclasses import dataclass

from .diff_applier import apply_unified_diff
from .format_detector import OutputFormat, detect_format
from .fragment_applier import apply_fragment


@dataclass
class NormalizationResult:
    """Result of normalizing an LLM output.

    Attributes:
        new_code: Normalized full file, or None on failure.
        format: Detected format (FULL_FILE, DIFF, FRAGMENT, UNKNOWN).
        success: True if ``new_code`` is a valid full file.
        error: Human-readable error message if ``success`` is False.
    """

    new_code: str | None
    format: OutputFormat
    success: bool
    error: str | None = None


def normalize_output(
    output: str,
    old_code: str,
) -> NormalizationResult:
    """Normalize ``output`` to a full file (``new_code``).

    Args:
        output: Raw LLM output.
        old_code: Original file content.

    Returns:
        NormalizationResult with ``new_code`` if successful.
    """
    fmt = detect_format(output, old_code)

    if fmt == OutputFormat.FULL_FILE:
        return NormalizationResult(
            new_code=output,
            format=fmt,
            success=True,
        )

    if fmt == OutputFormat.UNIFIED_DIFF:
        new_code = apply_unified_diff(old_code, output)
        if new_code is None:
            return NormalizationResult(
                new_code=None,
                format=fmt,
                success=False,
                error="Failed to apply unified diff",
            )
        return NormalizationResult(
            new_code=new_code,
            format=fmt,
            success=True,
        )

    if fmt == OutputFormat.FRAGMENT:
        new_code = apply_fragment(old_code, output)
        if new_code is None:
            return NormalizationResult(
                new_code=None,
                format=fmt,
                success=False,
                error="Failed to apply fragment (unsupported shape)",
            )
        return NormalizationResult(
            new_code=new_code,
            format=fmt,
            success=True,
        )

    return NormalizationResult(
        new_code=None,
        format=fmt,
        success=False,
        error="Unknown output format",
    )


__all__ = ["NormalizationResult", "normalize_output"]
