# tests/tools/patch/apply_patch/test_hunk_parser.py

from __future__ import annotations

from forgecode.tools.patch.apply_patch.hunk_parser import (
    is_hunk_header,
    parse_hunk_header,
)


# ---------------------------------------------------------------------------
# is_hunk_header
# ---------------------------------------------------------------------------


def test_is_hunk_header_true():
    assert is_hunk_header("@@ -1,2 +3,4 @@") is True


def test_is_hunk_header_with_context():
    assert is_hunk_header("@@ -1,2 +3,4 @@ def foo():") is True


def test_is_hunk_header_false():
    assert is_hunk_header("-removed") is False
    assert is_hunk_header("+added") is False
    assert is_hunk_header(" context") is False


# ---------------------------------------------------------------------------
# parse_hunk_header
# ---------------------------------------------------------------------------


def test_parse_simple_header():
    result = parse_hunk_header("@@ -1,3 +1,3 @@")
    assert result == {
        "old_start": 1,
        "old_count": 3,
        "new_start": 1,
        "new_count": 3,
    }


def test_parse_header_no_count():
    """@@ -1 +1 @@ → count par défaut = 1."""
    result = parse_hunk_header("@@ -1 +1 @@")
    assert result == {
        "old_start": 1,
        "old_count": 1,
        "new_start": 1,
        "new_count": 1,
    }


def test_parse_header_different_ranges():
    result = parse_hunk_header("@@ -5,10 +15,20 @@")
    assert result == {
        "old_start": 5,
        "old_count": 10,
        "new_start": 15,
        "new_count": 20,
    }


def test_parse_header_with_context():
    result = parse_hunk_header("@@ -1,2 +3,4 @@ def foo():")
    assert result is not None
    assert result["old_start"] == 1
    assert result["new_count"] == 4


def test_parse_invalid_header():
    assert parse_hunk_header("@@ invalid @@") is None
    assert parse_hunk_header("not a hunk") is None
    assert parse_hunk_header("") is None
