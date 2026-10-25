# tools/patch/generate_patch_from_instructions/fragment_applier.py

"""Apply a fragment to a source file (best-effort).

A fragment is a piece of code (function, class, block) that the
LLM returned instead of a full file or a diff. We use heuristics
to decide how to integrate it:

    1. If the fragment is a new definition (def/class):
       - If the definition name already exists in old_code: replace it.
       - Otherwise: insert it before the ``if __name__`` block.

    2. If the fragment is an indented block (method body, etc.):
       - Try to find a matching context in old_code and replace.
       - Otherwise: fail (can't apply blindly).

    3. Otherwise: fail (can't apply).

Design:
    - Best-effort: on ambiguous cases, fail rather than corrupt.
    - Never raises: returns None on any error.
"""

from __future__ import annotations

import re


def apply_fragment(
    old_code: str,
    fragment: str,
) -> str | None:
    """Apply ``fragment`` to ``old_code`` (best-effort).

    Args:
        old_code: Original file content.
        fragment: Fragment (def/class/block).

    Returns:
        New file content, or None if the fragment cannot be applied.
    """
    if not old_code or not fragment or not fragment.strip():
        return None

    fragment = fragment.strip()

    # 1. New definition (def/class)
    if _looks_like_definition(fragment):
        return _apply_definition(old_code, fragment)

    # 2. Indented block (method body, etc.)
    if _looks_like_indented_block(fragment):
        return _apply_indented_block(old_code, fragment)

    return None


# ---------------------------------------------------------------------------
# HEURISTICS
# ---------------------------------------------------------------------------


def _looks_like_definition(text: str) -> bool:
    """Return True if ``text`` starts with a def/class/@ decorator."""
    first_line = text.splitlines()[0].strip()
    return first_line.startswith(("def ", "class ", "@"))


def _looks_like_indented_block(text: str) -> bool:
    """Return True if ``text`` starts with indented lines."""
    lines = text.splitlines()
    if not lines:
        return False
    return lines[0].startswith(("    ", "\t"))


def _extract_definition_name(fragment: str) -> str | None:
    """Extract the name of a def/class from ``fragment``.

    Handles decorators: skips leading ``@...`` lines, then parses
    ``def name`` or ``class name``.
    """
    for line in fragment.splitlines():
        stripped = line.strip()
        if stripped.startswith("@"):
            continue
        m = re.match(r"(?:async\s+)?(?:def|class)\s+(\w+)", stripped)
        if m:
            return m.group(1)
    return None


# ---------------------------------------------------------------------------
# APPLIERS
# ---------------------------------------------------------------------------


def _apply_definition(old_code: str, fragment: str) -> str | None:
    """Apply a def/class fragment to ``old_code``.

    Strategy:
        1. If the definition name already exists in old_code:
           - Replace the existing block with the new one.
        2. Otherwise: insert before the ``if __name__`` block,
           or append at the end.
    """
    name = _extract_definition_name(fragment)
    if name is None:
        return None

    # Check if definition already exists
    existing_block = _find_definition_block(old_code, name)
    if existing_block is not None:
        start, end = existing_block
        lines = old_code.splitlines(keepends=True)
        return "".join(lines[:start]) + fragment + "\n" + "".join(lines[end:])

    # Insert before if __name__ block
    return _insert_before_main(old_code, fragment)


def _apply_indented_block(old_code: str, fragment: str) -> str | None:
    """Apply an indented block fragment (best-effort).

    Currently not supported: returning None to fail gracefully.
    A full implementation would need to match the block's context
    (e.g. parent function name + surrounding lines).
    """
    # TODO(phase-2): implement indented block matching.
    return None


# ---------------------------------------------------------------------------
# HELPERS
# ---------------------------------------------------------------------------


def _find_definition_block(
    code: str,
    name: str,
) -> tuple[int, int] | None:
    """Find the (start, end) line numbers of a def/class block.

    Args:
        code: Source code.
        name: Definition name (function or class).

    Returns:
        (start_line, end_line) tuple (0-based, end exclusive),
        or None if not found.

    Note: this is a heuristic: it doesn't handle nested
    definitions with the same name (rare in practice).
    """
    lines = code.splitlines(keepends=True)
    pattern = re.compile(
        rf"^(?:async\s+)?(?:def|class)\s+{re.escape(name)}\s*[\(:]"
    )

    # Find start line + base indentation
    start: int | None = None
    base_indent: int | None = None

    for i, line in enumerate(lines):
        if pattern.match(line):
            start = i
            base_indent = len(line) - len(line.lstrip())
            break

    if start is None or base_indent is None:
        return None

    # Find end: next line with indentation <= indent (excluding blank lines)
    end = len(lines)
    for i in range(start + 1, len(lines)):
        line = lines[i]
        if not line.strip():
            continue
        current_indent = len(line) - len(line.lstrip())
        if current_indent <= base_indent:
            end = i
            break

    return (start, end)


def _insert_before_main(code: str, fragment: str) -> str:
    """Insert ``fragment`` before ``if __name__`` block (or append)."""
    lines = code.splitlines(keepends=True)
    for i, line in enumerate(lines):
        if line.strip().startswith("if __name__"):
            return "".join(lines[:i]) + fragment + "\n\n" + "".join(lines[i:])
    return code.rstrip() + "\n\n" + fragment + "\n"


__all__ = ["apply_fragment"]
