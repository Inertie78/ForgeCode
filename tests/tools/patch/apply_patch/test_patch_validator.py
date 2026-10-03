# tests/tools/patch/apply_patch/test_patch_validator.py

from __future__ import annotations

import pytest

from forgecode.tools.patch.apply_patch.patch_validator import validate_patch
from tests.tools.patch.apply_patch import conftest as fixtures


# ---------------------------------------------------------------------------
# Cas valides
# ---------------------------------------------------------------------------


def test_valid_simple_patch():
    assert validate_patch(fixtures.VALID_SIMPLE_PATCH) is None


def test_valid_add_file_patch():
    assert validate_patch(fixtures.VALID_ADD_FILE_PATCH) is None


def test_valid_multi_hunk_patch():
    assert validate_patch(fixtures.VALID_MULTI_HUNK_PATCH) is None


def test_valid_patch_with_crlf():
    patch = fixtures.VALID_SIMPLE_PATCH.replace("\n", "\r\n")
    assert validate_patch(patch) is None


# ---------------------------------------------------------------------------
# Cas invalides
# ---------------------------------------------------------------------------


def test_invalid_not_a_string():
    assert validate_patch(None) == "Patch must be a string."  # type: ignore[arg-type]
    assert validate_patch(123) == "Patch must be a string."  # type: ignore[arg-type]


def test_invalid_empty_string():
    error = validate_patch("")
    assert error is not None
    assert "empty" in error.lower()


def test_invalid_whitespace_only():
    error = validate_patch("   \n\t  \n")
    assert error is not None
    assert "empty" in error.lower()


def test_invalid_too_short():
    error = validate_patch(fixtures.INVALID_TOO_SHORT)
    assert error is not None
    assert "too short" in error


def test_invalid_missing_old_header():
    error = validate_patch(fixtures.INVALID_MISSING_OLD_HEADER)
    assert error is not None
    assert "---" in error


def test_invalid_missing_new_header():
    error = validate_patch(fixtures.INVALID_MISSING_NEW_HEADER)
    assert error is not None
    assert "+++" in error


def test_invalid_bad_hunk_header():
    error = validate_patch(fixtures.INVALID_BAD_HUNK_HEADER)
    assert error is not None
    assert "hunk header" in error.lower()


def test_invalid_old_count_mismatch():
    error = validate_patch(fixtures.INVALID_COUNT_MISMATCH_OLD)
    assert error is not None
    assert "old-line" in error


def test_invalid_new_count_mismatch():
    error = validate_patch(fixtures.INVALID_COUNT_MISMATCH_NEW)
    assert error is not None
    assert "new-line" in error


def test_invalid_malformed_hunk_line():
    error = validate_patch(fixtures.INVALID_MALFORMED_LINE)
    assert error is not None
    assert "malformed" in error.lower()


def test_invalid_no_hunk():
    error = validate_patch(fixtures.INVALID_NO_HUNK)
    assert error is not None
    assert "hunk" in error.lower()

class TestParseHunkHeader:
    """Tests unitaires du parser de header @@ (refactoring C → A)."""

    def test_basic(self):
        from forgecode.tools.patch.generate_patch_from_instructions.patch_validator import (
            _parse_hunk_header,
        )
        assert _parse_hunk_header("@@ -1,3 +1,4 @@") == (3, 4)

    def test_counts_default_to_one(self):
        """@@ -1 +1 @@ → counts implicites à 1."""
        from forgecode.tools.patch.generate_patch_from_instructions.patch_validator import (
            _parse_hunk_header,
        )
        assert _parse_hunk_header("@@ -1 +1 @@") == (1, 1)

    def test_with_context(self):
        """@@ -10,2 +20,3 @@ def foo(): → counts ok."""
        from forgecode.tools.patch.generate_patch_from_instructions.patch_validator import (
            _parse_hunk_header,
        )
        assert _parse_hunk_header("@@ -10,2 +20,3 @@ def foo():") == (2, 3)

    def test_invalid(self):
        from forgecode.tools.patch.generate_patch_from_instructions.patch_validator import (
            _parse_hunk_header,
        )
        assert _parse_hunk_header("not a header") is None
