# tests/tools/patch/generate_patch_from_instructions/test_format_detector.py

"""Tests for format_detector."""

import pytest

from forgecode.tools.patch.generate_patch_from_instructions.format_detector import (
    OutputFormat,
    detect_format,
)


OLD_CODE = '''"""Module docstring."""
import os
from pathlib import Path


def hello():
    """Say hello."""
    print("hello")


if __name__ == "__main__":
    hello()
'''


# ---------------------------------------------------------------------------
# UNIFIED DIFF
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("prefix", [
    "--- a/app.py\n+++ b/app.py\n@@ -1,3 +1,3 @@\n line\n",
    "+++ b/app.py\n@@ -1 +1 @@\n line\n",
    "@@ -1,3 +1,4 @@\n line\n",
    "diff --git a/app.py b/app.py\n--- a/app.py\n",
])
def test_detect_unified_diff(prefix):
    assert detect_format(prefix, OLD_CODE) == OutputFormat.UNIFIED_DIFF


# ---------------------------------------------------------------------------
# FULL FILE (docstring module OU import OU 2+ defs)
# ---------------------------------------------------------------------------


def test_detect_full_file_with_imports():
    """Full file with imports -> FULL_FILE."""
    assert detect_format(OLD_CODE, OLD_CODE) == OutputFormat.FULL_FILE


def test_detect_full_file_with_docstring_and_def():
    """Full file with module docstring + 1 def -> FULL_FILE."""
    code = '"""Module."""\n\n\ndef hello():\n    print("hello")\n'
    assert detect_format(code, OLD_CODE) == OutputFormat.FULL_FILE


def test_detect_full_file_with_import_and_def():
    """Full file with import + 1 def -> FULL_FILE."""
    code = 'import os\n\n\ndef hello():\n    print("hello")\n'  # 40 chars
    assert detect_format(code, OLD_CODE) == OutputFormat.FULL_FILE  # OLD_CODE = 180 chars

def test_detect_full_file_with_two_defs():
    """Full file with 2+ defs -> FULL_FILE."""
    code = 'def foo():\n    pass\n\n\ndef bar():\n    pass\n'  # 44 chars
    assert detect_format(code, OLD_CODE) == OutputFormat.FULL_FILE

def test_detect_full_file_with_class_and_docstring():
    """Full file with class + module docstring -> FULL_FILE."""
    code = '"""Module."""\n\n\nclass Foo:\n    """Doc."""\n    pass\n'
    assert detect_format(code, OLD_CODE) == OutputFormat.FULL_FILE


# ---------------------------------------------------------------------------
# FRAGMENT (1 seule def sans docstring module ni import)
# ---------------------------------------------------------------------------


def test_detect_fragment_short():
    """Single short def -> FRAGMENT."""
    fragment = 'def new_func():\n    pass\n'
    assert detect_format(fragment, OLD_CODE) == OutputFormat.FRAGMENT


def test_detect_fragment_single_function_no_docstring():
    """Single function with internal docstring but no module docstring -> FRAGMENT."""
    code = 'def hello():\n    """Doc."""\n    print("hello")\n'
    assert detect_format(code, OLD_CODE) == OutputFormat.FRAGMENT


def test_detect_fragment_single_class_no_docstring():
    """Single class with internal docstring but no module docstring -> FRAGMENT."""
    code = 'class Foo:\n    """Doc."""\n    pass\n'
    assert detect_format(code, OLD_CODE) == OutputFormat.FRAGMENT


def test_detect_fragment_indented_block():
    """Indented block -> FRAGMENT."""
    fragment = '    if x:\n        return True\n'
    assert detect_format(fragment, OLD_CODE) == OutputFormat.FRAGMENT


def test_detect_fragment_size_heuristic():
    """Short fragment with decorator -> FRAGMENT."""
    fragment = "@app.route('/login')\ndef login():\n    pass\n"
    assert detect_format(fragment, OLD_CODE) == OutputFormat.FRAGMENT


# ---------------------------------------------------------------------------
# UNKNOWN
# ---------------------------------------------------------------------------


def test_detect_unknown_empty():
    assert detect_format("", OLD_CODE) == OutputFormat.UNKNOWN


def test_detect_unknown_whitespace():
    assert detect_format("   \n\n  ", OLD_CODE) == OutputFormat.UNKNOWN


# ---------------------------------------------------------------------------
# EDGE CASES
# ---------------------------------------------------------------------------


def test_detect_full_file_no_old_code():
    assert detect_format(OLD_CODE, None) == OutputFormat.FULL_FILE


def test_detect_short_valid_python_with_import():
    """Short but valid Python with import -> FULL_FILE (import is strong signal)."""
    short = '"""Doc."""\nimport os\n\nprint(os.getcwd())\n'
    assert detect_format(short, OLD_CODE) == OutputFormat.FULL_FILE
