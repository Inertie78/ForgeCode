# tests/tools/project/find_symbol/test_searcher.py

from __future__ import annotations

from pathlib import Path

from forgecode.tools.project.find_symbol.constants import PATTERNS
from forgecode.tools.project.find_symbol.searcher import search_in_file


PY_PATTERNS = PATTERNS["python"]
JS_PATTERNS = PATTERNS["javascript"]


# ---------------------------------------------------------------------------
# Cas de base
# ---------------------------------------------------------------------------


def test_search_finds_python_function(tmp_path: Path):
    f = tmp_path / "test.py"
    f.write_text(
        "def greet(name):\n"
        "    return name\n",
        encoding="utf-8",
    )

    results = search_in_file(
        path=f,
        root=tmp_path,
        patterns=PY_PATTERNS,
        types_to_search=["function"],
        symbol_name="greet",
        language="python",
    )

    assert len(results) == 1
    assert results[0]["name"] == "greet"
    assert results[0]["symbol"] == "greet"
    assert results[0]["type"] == "function"
    assert results[0]["line"] == 1
    assert results[0]["language"] == "python"
    assert results[0]["file"] == "test.py"
    assert "greet" in results[0]["content"]


def test_search_no_match(tmp_path: Path):
    f = tmp_path / "test.py"
    f.write_text("def other():\n    pass\n", encoding="utf-8")

    results = search_in_file(
        path=f,
        root=tmp_path,
        patterns=PY_PATTERNS,
        types_to_search=["function"],
        symbol_name="greet",
        language="python",
    )

    assert results == []


def test_search_empty_file(tmp_path: Path):
    f = tmp_path / "empty.py"
    f.write_text("", encoding="utf-8")

    results = search_in_file(
        path=f,
        root=tmp_path,
        patterns=PY_PATTERNS,
        types_to_search=["function"],
        symbol_name="greet",
        language="python",
    )

    assert results == []


# ---------------------------------------------------------------------------
# Types multiples
# ---------------------------------------------------------------------------


def test_search_class(tmp_path: Path):
    f = tmp_path / "test.py"
    f.write_text("class Greeter:\n    pass\n", encoding="utf-8")

    results = search_in_file(
        path=f,
        root=tmp_path,
        patterns=PY_PATTERNS,
        types_to_search=["class"],
        symbol_name="Greeter",
        language="python",
    )

    assert len(results) == 1
    assert results[0]["type"] == "class"


def test_search_all_types(tmp_path: Path):
    f = tmp_path / "test.py"
    f.write_text(
        "def greet():\n    pass\n"
        "class Greeter:\n    pass\n",
        encoding="utf-8",
    )

    results = search_in_file(
        path=f,
        root=tmp_path,
        patterns=PY_PATTERNS,
        types_to_search=["function", "class"],
        symbol_name="Greeter",
        language="python",
    )

    assert len(results) == 1
    assert results[0]["type"] == "class"


# ---------------------------------------------------------------------------
# Plusieurs occurrences
# ---------------------------------------------------------------------------


def test_search_multiple_occurrences(tmp_path: Path):
    f = tmp_path / "test.py"
    f.write_text(
        "def greet():\n"
        "    pass\n"
        "\n"
        "def greet_again():\n"
        "    pass\n"
        "\n"
        "greet = 1\n",
        encoding="utf-8",
    )

    results = search_in_file(
        path=f,
        root=tmp_path,
        patterns=PY_PATTERNS,
        types_to_search=["function", "variable"],
        symbol_name="greet",
        language="python",
    )

    # Uniquement la fonction greet (ligne 1) + la variable greet (ligne 7)
    assert len(results) >= 2
    types = {r["type"] for r in results}
    assert "function" in types


# ---------------------------------------------------------------------------
# JavaScript
# ---------------------------------------------------------------------------


def test_search_js_function(tmp_path: Path):
    f = tmp_path / "app.js"
    f.write_text(
        "function greet() {\n"
        "    return 'hello';\n"
        "}\n",
        encoding="utf-8",
    )

    results = search_in_file(
        path=f,
        root=tmp_path,
        patterns=JS_PATTERNS,
        types_to_search=["function"],
        symbol_name="greet",
        language="javascript",
    )

    assert len(results) == 1
    assert results[0]["name"] == "greet"
    assert results[0]["language"] == "javascript"


def test_search_js_variable_uses_second_group(tmp_path: Path):
    """Le pattern JS 'variable' a 2 groupes (const/let/var + nom)."""
    f = tmp_path / "app.js"
    f.write_text(
        "const answer = 42;\n"
        "let count = 0;\n"
        "var total = 100;\n",
        encoding="utf-8",
    )

    results = search_in_file(
        path=f,
        root=tmp_path,
        patterns=JS_PATTERNS,
        types_to_search=["variable"],
        symbol_name="answer",
        language="javascript",
    )

    assert len(results) == 1
    assert results[0]["name"] == "answer"


# ---------------------------------------------------------------------------
# Cas limites
# ---------------------------------------------------------------------------


def test_search_ignores_commented_code(tmp_path: Path):
    """Un symbole en commentaire ne doit PAS être détecté."""
    f = tmp_path / "test.py"
    f.write_text(
        "# def greet():\n"
        "x = 1\n",
        encoding="utf-8",
    )

    results = search_in_file(
        path=f,
        root=tmp_path,
        patterns=PY_PATTERNS,
        types_to_search=["function"],
        symbol_name="greet",
        language="python",
    )

    # Le regex `^\s*def\s+` ne matche pas une ligne commençant par `#`
    assert results == []

def test_search_matches_real_code_not_comment(tmp_path: Path):
    """Le symbole en code réel est détecté, en commentaire non."""
    f = tmp_path / "test.py"
    f.write_text(
        "# def greet():\n"     # commentaire → ignoré
        "def greet():\n"       # code réel → détecté
        "    pass\n",
        encoding="utf-8",
    )

    results = search_in_file(
        path=f,
        root=tmp_path,
        patterns=PY_PATTERNS,
        types_to_search=["function"],
        symbol_name="greet",
        language="python",
    )

    # Une seule occurrence (ligne 2, pas la ligne 1)
    assert len(results) == 1
    assert results[0]["line"] == 2

def test_search_unreadable_file_returns_empty(tmp_path: Path):
    f = tmp_path / "binary.py"
    f.write_bytes(b"\xff\xfe\x00\x01\x02\x03")

    results = search_in_file(
        path=f,
        root=tmp_path,
        patterns=PY_PATTERNS,
        types_to_search=["function"],
        symbol_name="greet",
        language="python",
    )

    # errors="ignore" tolère → résultat vide, pas d'exception
    assert results == []


def test_search_relative_path_uses_root(tmp_path: Path):
    sub = tmp_path / "sub"
    sub.mkdir()
    f = sub / "test.py"
    f.write_text("def greet():\n    pass\n", encoding="utf-8")

    results = search_in_file(
        path=f,
        root=tmp_path,
        patterns=PY_PATTERNS,
        types_to_search=["function"],
        symbol_name="greet",
        language="python",
    )

    assert len(results) == 1
    assert results[0]["file"] == "sub/test.py"
