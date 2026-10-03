# tests/tools/patch/apply_patch/test_path_validator.py

from __future__ import annotations

from pathlib import Path

from forgecode.tools.patch.apply_patch.path_validator import validate_patch_paths


# ---------------------------------------------------------------------------
# Cas valides
# ---------------------------------------------------------------------------


def test_valid_relative_path(tmp_path: Path):
    patch = (
        "--- a/hello.py\n"
        "+++ b/hello.py\n"
        "@@ -1,1 +1,1 @@\n"
        "-x\n"
        "+y\n"
    )
    assert validate_patch_paths(patch, str(tmp_path)) is None


def test_valid_dev_null(tmp_path: Path):
    patch = (
        "--- /dev/null\n"
        "+++ b/new.py\n"
        "@@ -0,0 +1,1 @@\n"
        "+new\n"
    )
    assert validate_patch_paths(patch, str(tmp_path)) is None


def test_valid_both_dev_null(tmp_path: Path):
    patch = (
        "--- /dev/null\n"
        "+++ /dev/null\n"
        "@@ -0,0 +1,1 @@\n"
        "+new\n"
    )
    assert validate_patch_paths(patch, str(tmp_path)) is None


def test_valid_subdirectory(tmp_path: Path):
    patch = (
        "--- a/sub/dir/file.py\n"
        "+++ b/sub/dir/file.py\n"
        "@@ -1,1 +1,1 @@\n"
        "-x\n"
        "+y\n"
    )
    assert validate_patch_paths(patch, str(tmp_path)) is None


# ---------------------------------------------------------------------------
# Cas invalides
# ---------------------------------------------------------------------------


def test_reject_path_traversal(tmp_path: Path):
    patch = (
        "--- a/../../../etc/passwd\n"
        "+++ b/../../../etc/passwd\n"
        "@@ -1,1 +1,1 @@\n"
        "-x\n"
        "+y\n"
    )
    error = validate_patch_paths(patch, str(tmp_path))
    assert error is not None
    assert "outside" in error.lower()


def test_reject_absolute_path(tmp_path: Path):
    patch = (
        "--- /etc/passwd\n"
        "+++ /etc/passwd\n"
        "@@ -1,1 +1,1 @@\n"
        "-x\n"
        "+y\n"
    )
    error = validate_patch_paths(patch, str(tmp_path))
    assert error is not None
    assert "outside" in error.lower()


def test_reject_mixed_traversal(tmp_path: Path):
    patch = (
        "--- a/hello.py\n"
        "+++ b/../../outside.py\n"
        "@@ -1,1 +1,1 @@\n"
        "-x\n"
        "+y\n"
    )
    error = validate_patch_paths(patch, str(tmp_path))
    assert error is not None
    assert "outside" in error.lower()


def test_reject_empty_path(tmp_path: Path):
    patch = (
        "--- \n"
        "+++ b/file.py\n"
        "@@ -1,1 +1,1 @@\n"
        "-x\n"
        "+y\n"
    )
    error = validate_patch_paths(patch, str(tmp_path))
    assert error is not None


def test_reject_no_headers(tmp_path: Path):
    patch = (
        "@@ -1,1 +1,1 @@\n"
        "-x\n"
        "+y\n"
    )
    error = validate_patch_paths(patch, str(tmp_path))
    assert error is not None
    assert "file paths" in error.lower()


# ---------------------------------------------------------------------------
# Cas avec tabulation (patch git)
# ---------------------------------------------------------------------------


def test_handles_git_tab_suffix(tmp_path: Path):
    """Format `--- a/file.py\\t2025-01-01` doit être accepté."""
    patch = (
        "--- a/file.py\t2025-01-01 12:00:00\n"
        "+++ b/file.py\t2025-01-01 12:00:00\n"
        "@@ -1,1 +1,1 @@\n"
        "-x\n"
        "+y\n"
    )
    assert validate_patch_paths(patch, str(tmp_path)) is None
