# tests/agents/specialized/reviewer/test_ast_imports.py

"""Tests unitaires pour ast_checks.imports.check_missing_imports."""

from __future__ import annotations

from pathlib import Path

from forgecode.agents.specialized.reviewer.ast_checks import (
    check_missing_imports,
)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _write_py(tmp_path: Path, name: str, content: str) -> str:
    p = tmp_path / name
    p.write_text(content, encoding="utf-8")
    return str(p)


# ---------------------------------------------------------------------------
# Cas de base
# ---------------------------------------------------------------------------

class TestMissingImportsBasic:
    def test_missing_import_repro_bug_1(self, tmp_path: Path) -> None:
        """Reproduction du bug #1 : greet() appelé sans import."""
        src = "def main():\n    return greet('world')\n"
        path = _write_py(tmp_path, "cli.py", src)
        result = check_missing_imports(path)
        assert len(result) == 1
        assert result[0]["symbol"] == "greet"
        assert result[0]["line"] == 2

    def test_import_present(self, tmp_path: Path) -> None:
        src = "from x import greet\ndef main():\n    return greet('world')\n"
        path = _write_py(tmp_path, "cli.py", src)
        assert check_missing_imports(path) == []

    def test_builtin(self, tmp_path: Path) -> None:
        src = "def f():\n    return len([1, 2])\n"
        path = _write_py(tmp_path, "ok.py", src)
        assert check_missing_imports(path) == []

    def test_local_def(self, tmp_path: Path) -> None:
        src = "def greet(n):\n    return n\ndef main():\n    return greet('x')\n"
        path = _write_py(tmp_path, "ok.py", src)
        assert check_missing_imports(path) == []

    def test_class_method(self, tmp_path: Path) -> None:
        src = (
            "class Foo:\n"
            "    def bar(self):\n"
            "        return 1\n"
            "def f():\n"
            "    return Foo().bar()\n"
        )
        path = _write_py(tmp_path, "ok.py", src)
        assert check_missing_imports(path) == []


# ---------------------------------------------------------------------------
# Anti-faux-positifs
# ---------------------------------------------------------------------------

class TestFalsePositivesAvoided:
    def test_if_type_checking(self, tmp_path: Path) -> None:
        src = (
            "from typing import TYPE_CHECKING\n"
            "if TYPE_CHECKING:\n"
            "    from x import Greet\n"
            "def f():\n"
            "    return Greet\n"
        )
        path = _write_py(tmp_path, "ok.py", src)
        assert check_missing_imports(path) == []

    def test_dynamic_import_unverifiable(self, tmp_path: Path) -> None:
        src = (
            "import importlib\n"
            "m = importlib.import_module('os')\n"
            "def f():\n"
            "    return greet()\n"
        )
        path = _write_py(tmp_path, "unv.py", src)
        # Unverifiable → pas de missing_import remonté
        assert check_missing_imports(path) == []

    def test_attribute_access(self, tmp_path: Path) -> None:
        src = "import os\ndef f():\n    return os.path.join('a', 'b')\n"
        path = _write_py(tmp_path, "ok.py", src)
        assert check_missing_imports(path) == []

    def test_special_names(self, tmp_path: Path) -> None:
        src = "def f():\n    return __name__\n"
        path = _write_py(tmp_path, "ok.py", src)
        assert check_missing_imports(path) == []


# ---------------------------------------------------------------------------
# Cas non vérifiables (retournent [])
# ---------------------------------------------------------------------------

class TestUnverifiable:
    def test_non_python_file(self, tmp_path: Path) -> None:
        p = tmp_path / "foo.txt"
        p.write_text("def f(): return greet()", encoding="utf-8")
        assert check_missing_imports(str(p)) == []

    def test_missing_file(self, tmp_path: Path) -> None:
        assert check_missing_imports(str(tmp_path / "nope.py")) == []

    def test_syntax_error(self, tmp_path: Path) -> None:
        src = "def f(:\n    return 1\n"
        path = _write_py(tmp_path, "broken.py", src)
        assert check_missing_imports(path) == []

    def test_empty_file(self, tmp_path: Path) -> None:
        path = _write_py(tmp_path, "empty.py", "")
        assert check_missing_imports(path) == []


# ---------------------------------------------------------------------------
# Structure de la sortie
# ---------------------------------------------------------------------------

class TestOutputShape:
    def test_output_is_sorted_by_line(self, tmp_path: Path) -> None:
        src = (
            "def f():\n"
            "    a = foo()\n"
            "    b = bar()\n"
            "    return a + b\n"
        )
        path = _write_py(tmp_path, "multi.py", src)
        result = check_missing_imports(path)
        lines = [r["line"] for r in result]
        assert lines == sorted(lines)

    def test_duplicates_removed(self, tmp_path: Path) -> None:
        src = "def f():\n    return greet() + greet()\n"
        path = _write_py(tmp_path, "dup.py", src)
        result = check_missing_imports(path)
        # Un seul greet (même symbole, même ligne)
        assert len(result) == 1
