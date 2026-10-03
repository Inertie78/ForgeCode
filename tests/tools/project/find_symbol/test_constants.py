# tests/tools/project/find_symbol/test_constants.py

from __future__ import annotations

from forgecode.tools.project.find_symbol.constants import (
    ALL_LANGUAGES,
    ALL_SYMBOL_TYPES,
    IGNORE_DIRS,
    LANGUAGE_EXTENSIONS,
    PATTERNS,
)


def test_patterns_contains_python_and_javascript():
    assert "python" in PATTERNS
    assert "javascript" in PATTERNS


def test_python_patterns_have_all_types():
    py = PATTERNS["python"]
    assert "function" in py
    assert "class" in py
    assert "variable" in py
    assert "method" in py


def test_javascript_patterns_have_all_types():
    js = PATTERNS["javascript"]
    assert "function" in js
    assert "class" in js
    assert "variable" in js
    assert "method" in js


def test_language_extensions():
    assert LANGUAGE_EXTENSIONS["python"] == {".py"}
    assert ".js" in LANGUAGE_EXTENSIONS["javascript"]
    assert ".tsx" in LANGUAGE_EXTENSIONS["javascript"]


def test_ignore_dirs_contains_common_entries():
    assert ".git" in IGNORE_DIRS
    assert "__pycache__" in IGNORE_DIRS
    assert "node_modules" in IGNORE_DIRS
    assert ".venv" in IGNORE_DIRS


def test_ignore_dirs_is_frozenset():
    assert isinstance(IGNORE_DIRS, frozenset)


def test_all_constants():
    assert ALL_SYMBOL_TYPES == "all"
    assert ALL_LANGUAGES == "all"
