# tests/tools/patch/generate_patch_from_instructions/test_patch_validator.py

from forgecode.tools.patch.generate_patch_from_instructions.patch_validator import (
    validate_generated_patch,
)


# ---------------------------------------------------------
# Helper
# ---------------------------------------------------------

def _expect_error(patch, *keywords: str) -> str:
    """
    Vérifie que la validation retourne une erreur contenant
    tous les keywords (case-insensitive).

    Retourne le message d'erreur pour permettre des assertions
    supplémentaires.
    """
    error = validate_generated_patch(patch)
    assert error is not None, f"Expected an error for {patch!r}"
    lowered = error.lower()
    for keyword in keywords:
        assert keyword.lower() in lowered, (
            f"Expected {keyword!r} in {error!r}"
        )
    return error


# ---------------------------------------------------------
# Fixtures
# ---------------------------------------------------------

VALID_PATCH = (
    "--- f.py\n"
    "+++ f.py\n"
    "@@ -1,2 +1,2 @@\n"
    " def f():\n"
    "-    return 1\n"
    "+    return 2\n"
)


# ---------------------------------------------------------
# Tests
# ---------------------------------------------------------

class TestValidPatch:
    def test_valid(self):
        assert validate_generated_patch(VALID_PATCH) is None


class TestInvalidType:
    def test_none(self):
        _expect_error(None, "string")

    def test_int(self):
        _expect_error(42, "string")


class TestEmpty:
    def test_empty(self):
        _expect_error("", "empty")

    def test_whitespace(self):
        _expect_error("   \n", "empty")


class TestTooShort:
    def test_two_lines(self):
        patch = "--- f.py\n+++ f.py\n"
        _expect_error(patch, "too short")


class TestMissingHeader:
    def test_missing_dash_dash_dash(self):
        patch = "+++ f.py\n@@ -1 +1 @@\n-a\n+b\n"
        _expect_error(patch, "---")

    def test_missing_plus_plus_plus(self):
        patch = "--- f.py\n@@ -1 +1 @@\n-a\n+b\n"
        _expect_error(patch, "+++")


class TestMalformedHunk:
    def test_invalid_hunk_header(self):
        patch = "--- f.py\n+++ f.py\n@@ bad @@\n-a\n+b\n"
        _expect_error(patch, "invalid hunk header")

    def test_count_mismatch(self):
        patch = (
            "--- f.py\n"
            "+++ f.py\n"
            "@@ -1,3 +1,3 @@\n"
            "-a\n"
            "+b\n"
        )
        _expect_error(patch, "mismatch")

    def test_no_hunk(self):
        patch = "--- f.py\n+++ f.py\n"
        # Trop court → "too short"
        error = validate_generated_patch(patch)
        assert error is not None
