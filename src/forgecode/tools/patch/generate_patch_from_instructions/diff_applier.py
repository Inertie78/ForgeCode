# tools/patch/generate_patch_from_instructions/diff_applier.py

"""Apply a unified diff to a source file (robust, multi-strategy).

Strategy:
    1. Try the ``patch`` command (if available on the system).
       Most robust: handles context, offsets, fuzz.
    2. Fallback to pure-Python application (limited support).
       Only handles simple hunks (no offset, no fuzz).

The ``patch`` command is preferred because it's battle-tested
and handles edge cases (whitespace, offsets, fuzzy matching) that
a naive Python implementation would miss.

Security:
    - The ``patch`` command is invoked with ``-p0`` (no path stripping).
    - Files are written to a temp directory (never the real workspace).
    - Timeout of 10s to prevent hangs.
    - Never raises: returns None on any error.
"""

from __future__ import annotations

import shutil
import subprocess
import tempfile
from pathlib import Path


def apply_unified_diff(
    old_code: str,
    diff: str,
) -> str | None:
    """Apply a unified diff to ``old_code``.

    Args:
        old_code: Original file content.
        diff: Unified diff string (--- a/file, +++ b/file, @@ ...).

    Returns:
        New file content, or None if the diff cannot be applied.
    """
    if not old_code or not diff:
        return None

    # Strategy 1: patch command (robust)
    result = _apply_via_patch_command(old_code, diff)
    if result is not None:
        return result

    # Strategy 2: pure Python (limited)
    return _apply_via_python(old_code, diff)


# ---------------------------------------------------------------------------
# STRATEGY 1 — patch command
# ---------------------------------------------------------------------------


def _apply_via_patch_command(
    old_code: str,
    diff: str,
) -> str | None:
    """Apply ``diff`` via the ``patch`` command.

    Returns None if:
        - ``patch`` is not installed.
        - The command fails (returncode != 0).
        - Any exception occurs (timeout, OSError, ...).
    """
    if shutil.which("patch") is None:
        return None

    try:
        with tempfile.TemporaryDirectory() as tmpdir:
            tmp = Path(tmpdir)
            target = tmp / "target.py"
            target.write_text(old_code, encoding="utf-8")

            diff_file = tmp / "patch.diff"
            diff_file.write_text(diff, encoding="utf-8")

            result = subprocess.run(
                ["patch", "-p0", "--no-backup-if-mismatch",
                 str(target), str(diff_file)],
                capture_output=True,
                timeout=10,
                text=True,
                check=False,
            )

            if result.returncode != 0:
                return None

            return target.read_text(encoding="utf-8")
    except Exception:  # noqa: BLE001
        return None


# ---------------------------------------------------------------------------
# STRATEGY 2 — pure Python (limited)
# ---------------------------------------------------------------------------


def _apply_via_python(
    old_code: str,
    diff: str,
) -> str | None:
    """Apply ``diff`` via pure Python (limited).

    Only handles simple unified diffs. For complex cases (fuzzy
    matching, offsets), the ``patch`` command is required.

    Currently returns None (MVP). Full implementation would
    parse @@ hunks and apply them line-by-line.
    """
    # TODO(phase-2): implement full @@ hunk parser.
    # For now, return None to let the caller fallback to fragment
    # application or fail gracefully.
    return None


__all__ = ["apply_unified_diff"]
