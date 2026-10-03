# tests/tools/patch/apply_patch/test_hunk_validator.py

from __future__ import annotations

from forgecode.tools.patch.apply_patch.hunk_validator import (
    count_hunk_lines,
    validate_hunk_counts,
)


# ---------------------------------------------------------------------------
# count_hunk_lines
# ---------------------------------------------------------------------------


def test_count_context_only():
    lines = [" line1", " line2", " line3"]
    result = count_hunk_lines(lines)
    assert result == {"old": 3, "new": 3}


def test_count_additions_only():
    lines = ["+new1", "+new2"]
    result = count_hunk_lines(lines)
    assert result == {"old": 0, "new": 2}


def test_count_deletions_only():
    lines = ["-old1", "-old2"]
    result = count_hunk_lines(lines)
    assert result == {"old": 2, "new": 0}


def test_count_mixed():
    lines = [" context", "-removed", "+added", " more"]
    result = count_hunk_lines(lines)
    assert result == {"old": 3, "new": 3}


def test_count_skips_no_newline_marker():
    lines = [
        " line",
        r"\ No newline at end of file",
    ]
    result = count_hunk_lines(lines)
    assert result == {"old": 1, "new": 1}


def test_count_empty_line_error():
    lines = [" line1", "", " line2"]
    result = count_hunk_lines(lines)
    assert isinstance(result, str)
    assert "empty" in result.lower()


def test_count_invalid_prefix_error():
    lines = [" line1", "?weird"]
    result = count_hunk_lines(lines)
    assert isinstance(result, str)
    assert "malformed" in result.lower()


# ---------------------------------------------------------------------------
# validate_hunk_counts
# ---------------------------------------------------------------------------


def test_validate_counts_ok():
    assert validate_hunk_counts(2, 3, {"old": 2, "new": 3}) is None


def test_validate_counts_old_mismatch():
    error = validate_hunk_counts(5, 3, {"old": 2, "new": 3})
    assert error is not None
    assert "old-line" in error


def test_validate_counts_new_mismatch():
    error = validate_hunk_counts(2, 5, {"old": 2, "new": 3})
    assert error is not None
    assert "new-line" in error
