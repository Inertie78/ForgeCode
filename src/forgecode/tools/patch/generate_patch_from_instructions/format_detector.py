# tools/patch/generate_patch_from_instructions/format_detector.py

"""Detect the format of an LLM output (full file, diff, fragment).

The detection is heuristic-based: no LLM call, no expensive parsing.
The goal is to route the output to the correct normalizer.

Formats detected:
    - FULL_FILE    : a complete, ast-parseable Python module
    - UNIFIED_DIFF : a unified diff (--- a/file, +++ b/file, @@ ...)
    - FRAGMENT     : a piece of code (function, class, block) that
                     cannot be applied as-is
    - UNKNOWN      : empty or unparseable output

Design:
    - Pure functions, no side effects, easy to unit-test.
    - Heuristics ordered from most specific to most general.
    - Strong signals (docstring, import, 2+ defs) override the size
      check: a 40-char file with a docstring IS a full file.
    - The size check only applies to ambiguous cases (0-1 def, no
      import, no docstring) to detect small fragments.
    - Never raises: returns UNKNOWN on any error.
"""

from __future__ import annotations

import ast
from enum import Enum


class OutputFormat(str, Enum):
    """Format of an LLM output."""

    FULL_FILE = "full_file"
    UNIFIED_DIFF = "unified_diff"
    FRAGMENT = "fragment"
    UNKNOWN = "unknown"


# ---------------------------------------------------------------------------
# DETECTION
# ---------------------------------------------------------------------------


def detect_format(
    output: str,
    old_code: str | None = None,
) -> OutputFormat:
    """Detect the format of ``output``.

    Args:
        output: Raw LLM output (may be empty).
        old_code: Original file content (optional, used to detect
            fragments by size comparison).

    Returns:
        OutputFormat enum value.
    """
    if not output or not output.strip():
        return OutputFormat.UNKNOWN

    stripped = output.strip()

    # 1. Unified diff (strongest signal)
    if _looks_like_unified_diff(stripped):
        return OutputFormat.UNIFIED_DIFF

    # 2. Full file (valid Python with strong signals + size check
    #    only on ambiguous cases)
    if _looks_like_full_file(stripped, old_code):
        return OutputFormat.FULL_FILE

    # 3. Fragment (heuristic)
    if _looks_like_fragment(stripped, old_code):
        return OutputFormat.FRAGMENT

    return OutputFormat.UNKNOWN


# ---------------------------------------------------------------------------
# HEURISTICS
# ---------------------------------------------------------------------------


def _looks_like_unified_diff(text: str) -> bool:
    """Return True if ``text`` starts with unified diff markers.

    Args:
        text: LLM output.

    Returns:
        True if the text starts with ``---``, ``+++``, ``@@``, or
        ``diff --git``.
    """
    return (
        text.startswith("---")
        or text.startswith("+++")
        or text.startswith("@@")
        or text.startswith("diff --git")
    )


def _looks_like_full_file(
    text: str,
    old_code: str | None = None,
) -> bool:
    """Return True if ``text`` is a valid Python module.

    A full file must have at least one of (strong signals):
        - A module docstring (first line starts with ``\"\"\"`` or ``'''``)
        - An import statement
        - Two or more top-level definitions (def/class)

    The size check only applies to AMBIGUOUS cases (0-1 def, no
    import, no docstring). For strong signals, no size check is
    applied (a 40-char file with a docstring IS a full file).

    Args:
        text: LLM output.
        old_code: Original file content (optional, for size check).

    Returns:
        True if the output looks like a full file.
    """
    try:
        ast.parse(text)
    except SyntaxError:
        return False

    # Strong signal 1: module docstring
    if text.lstrip().startswith(('"""', "'''")):
        return True

    # Count imports and definitions
    has_import = False
    definition_count = 0
    for line in text.splitlines():
        stripped = line.lstrip()
        if stripped.startswith(("import ", "from ")):
            has_import = True
        elif stripped.startswith(("def ", "class ")):
            definition_count += 1

    # Strong signal 2: import
    if has_import:
        return True

    # Strong signal 3: 2+ definitions
    if definition_count >= 2:
        return True

    # Ambiguous case: 0-1 def, no import, no docstring.
    # Apply size check: if much smaller than old_code, it's a fragment.
    if old_code is not None:
        min_size = int(len(old_code) * 0.5)
        if len(text) < min_size:
            return False

    # Otherwise: a single def (with no import/docstring) is considered
    # a full file IF it's not too small.
    return True


def _looks_like_fragment(text: str, old_code: str | None) -> bool:
    """Return True if ``text`` looks like a fragment.

    Heuristics:
        - Much shorter than ``old_code`` (< 50%).
        - Starts with a def/class/indented block.

    Args:
        text: LLM output.
        old_code: Original file content (optional).

    Returns:
        True if the output looks like a fragment.
    """
    if not text:
        return False

    # Size heuristic (only if old_code provided)
    if old_code:
        size_ratio = len(text) / max(len(old_code), 1)
        if size_ratio < 0.5:
            return True

    # Shape heuristic
    first_line = text.splitlines()[0].strip()
    if first_line.startswith(("def ", "class ", "@", "if ", "for ", "while ")):
        # A fragment starting with a definition/control flow
        # (not a full file, which would start with imports/docstring)
        return True

    return False


__all__ = ["OutputFormat", "detect_format"]
