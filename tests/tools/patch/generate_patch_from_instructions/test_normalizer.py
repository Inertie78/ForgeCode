# tests/tools/patch/generate_patch_from_instructions/test_normalizer.py

"""Tests for normalizer.

Covers the three supported output formats:
    - full_file   : a complete Python module
    - unified_diff: a unified diff (--- a/file, +++ b/file)
    - fragment    : a piece of code (function, class, block)

Also covers error cases:
    - empty output
    - unknown format
    - diff application failure (no `patch` command)
"""

import shutil

import pytest

from forgecode.tools.patch.generate_patch_from_instructions.format_detector import (
    OutputFormat,
)
from forgecode.tools.patch.generate_patch_from_instructions.normalizer import (
    normalize_output,
)


# ---------------------------------------------------------------------------
# FIXTURES
# ---------------------------------------------------------------------------


OLD_CODE = '''"""Module."""
import os


def hello():
    """Say hello."""
    print("hello")


if __name__ == "__main__":
    hello()
'''


# ---------------------------------------------------------------------------
# FULL FILE
# ---------------------------------------------------------------------------


def test_normalize_full_file():
    """A full file is returned unchanged (format=FULL_FILE)."""
    result = normalize_output(OLD_CODE, OLD_CODE)
    assert result.success
    assert result.format == OutputFormat.FULL_FILE
    assert result.new_code is not None
    assert result.new_code == OLD_CODE


def test_normalize_full_file_with_docstring():
    """A full file with a module docstring is recognized as FULL_FILE."""
    code = '"""Module."""\n\n\ndef hello():\n    print("hello")\n'
    result = normalize_output(code, OLD_CODE)
    assert result.success
    assert result.format == OutputFormat.FULL_FILE
    assert result.new_code is not None


# ---------------------------------------------------------------------------
# FRAGMENT
# ---------------------------------------------------------------------------


def test_normalize_fragment_new_function():
    """A new function (fragment) is applied via append."""
    fragment = 'def new_func():\n    """Doc."""\n    return 42\n'
    result = normalize_output(fragment, OLD_CODE)
    assert result.success
    assert result.format == OutputFormat.FRAGMENT
    assert result.new_code is not None
    assert "new_func" in result.new_code
    # Original function preserved
    assert "def hello" in result.new_code


def test_normalize_fragment_short():
    """A very short fragment (< 50% of old_code) is detected as FRAGMENT."""
    fragment = "def small():\n    pass\n"
    result = normalize_output(fragment, OLD_CODE)
    # The fragment is detected as FRAGMENT (not FULL_FILE)
    assert result.format == OutputFormat.FRAGMENT


def test_normalize_fragment_no_import():
    """A fragment without imports is detected as FRAGMENT."""
    fragment = "def helper():\n    return 42\n"
    result = normalize_output(fragment, OLD_CODE)
    assert result.format == OutputFormat.FRAGMENT


# ---------------------------------------------------------------------------
# EMPTY / UNKNOWN
# ---------------------------------------------------------------------------


def test_normalize_empty_output():
    """Empty output → UNKNOWN, no new_code."""
    result = normalize_output("", OLD_CODE)
    assert not result.success
    assert result.format == OutputFormat.UNKNOWN
    assert result.new_code is None


def test_normalize_whitespace_output():
    """Whitespace-only output → UNKNOWN."""
    result = normalize_output("   \n\n  ", OLD_CODE)
    assert not result.success
    assert result.format == OutputFormat.UNKNOWN
    assert result.new_code is None


# ---------------------------------------------------------------------------
# UNIFIED DIFF
# ---------------------------------------------------------------------------


def test_normalize_diff_no_patch_command(monkeypatch):
    """If ``patch`` is not available, diff application fails gracefully.

    The diff is still detected as UNIFIED_DIFF, but application may
    fail (depending on the Python fallback). This test verifies that
    the failure is clean (no exception, no corrupted code).
    """
    # Simulate `patch` command unavailable
    monkeypatch.setattr(shutil, "which", lambda x: None)

    diff = """--- a/app.py
+++ b/app.py
@@ -1,5 +1,6 @@
 def hello():
     print("hello")
+    print("world")


 if __name__ == "__main__":
"""
    result = normalize_output(diff, OLD_CODE)

    # Diff is detected as UNIFIED_DIFF
    assert result.format == OutputFormat.UNIFIED_DIFF

    # Success depends on the Python fallback (currently None)
    if result.success:
        assert result.new_code is not None
        assert "world" in result.new_code
    else:
        assert result.new_code is None


def test_normalize_diff_valid(monkeypatch):
    """A valid unified diff is applied successfully (if `patch` is available)."""
    if shutil.which("patch") is None:
        pytest.skip("`patch` command not available")

    diff = """--- a/app.py
+++ b/app.py
@@ -1,5 +1,6 @@
 def hello():
     print("hello")
+    print("world")


 if __name__ == "__main__":
"""
    result = normalize_output(diff, OLD_CODE)
    assert result.format == OutputFormat.UNIFIED_DIFF
    assert result.success
    assert result.new_code is not None
    assert "world" in result.new_code
