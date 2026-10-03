# tests/tools/project/find_symbol/test_pattern_builder.py

from __future__ import annotations

from forgecode.tools.project.find_symbol.pattern_builder import (
    get_extensions_for_language,
    get_languages,
    get_patterns_for_language,
    select_types,
)


# ---------------------------------------------------------------------------
# get_languages
# ---------------------------------------------------------------------------


def test_get_languages_all():
    result = get_languages("all")
    assert "python" in result
    assert "javascript" in result
    assert len(result) == 2


def test_get_languages_python():
    assert get_languages("python") == ["python"]


def test_get_languages_javascript():
    assert get_languages("javascript") == ["javascript"]


def test_get_languages_unknown():
    assert get_languages("ruby") == []


# ---------------------------------------------------------------------------
# get_patterns_for_language
# ---------------------------------------------------------------------------


def test_get_patterns_python():
    patterns = get_patterns_for_language("python")
    assert "function" in patterns
    assert "class" in patterns


def test_get_patterns_unknown():
    assert get_patterns_for_language("ruby") == {}


# ---------------------------------------------------------------------------
# select_types
# ---------------------------------------------------------------------------


def test_select_types_all():
    patterns = {"function": "...", "class": "...", "variable": "..."}
    result = select_types(patterns, "all")
    assert set(result) == {"function", "class", "variable"}


def test_select_types_specific():
    patterns = {"function": "...", "class": "..."}
    assert select_types(patterns, "function") == ["function"]
    assert select_types(patterns, "class") == ["class"]


def test_select_types_unknown():
    patterns = {"function": "..."}
    assert select_types(patterns, "unknown") == []


# ---------------------------------------------------------------------------
# get_extensions_for_language
# ---------------------------------------------------------------------------


def test_get_extensions_python():
    assert get_extensions_for_language("python") == {".py"}


def test_get_extensions_unknown():
    assert get_extensions_for_language("ruby") == set()
