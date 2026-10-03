# tests/tools/patch/apply_patch/test_header_validator.py

from __future__ import annotations

from forgecode.tools.patch.apply_patch.header_validator import validate_headers


def test_valid_headers():
    lines = [
        "--- a/file.py",
        "+++ b/file.py",
        "@@ -1,1 +1,1 @@",
    ]
    assert validate_headers(lines) is None


def test_missing_old_header():
    lines = [
        "+++ b/file.py",
        "@@ -1,1 +1,1 @@",
        "-x",
    ]
    error = validate_headers(lines)
    assert error is not None
    assert "---" in error


def test_missing_new_header():
    lines = [
        "--- a/file.py",
        "@@ -1,1 +1,1 @@",
        "-x",
    ]
    error = validate_headers(lines)
    assert error is not None
    assert "+++" in error


def test_too_short():
    lines = ["--- a/file.py"]
    error = validate_headers(lines)
    assert error is not None
    assert "too short" in error


def test_empty_list():
    error = validate_headers([])
    assert error is not None
