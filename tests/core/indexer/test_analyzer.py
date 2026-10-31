# tests/core/indexer/test_analyzer.py

"""Tests for ``ProjectAnalyzer``."""

from __future__ import annotations

import dataclasses
from pathlib import Path

import pytest

from forgecode.core.indexer import (
    ClassInfo,
    FileAnalysis,
    FunctionInfo,
    ImportInfo,
    ProjectAnalyzer,
    ScannedFile,
)


# ─────────────────────────────────────────────────────────────────────
# Helpers
# ─────────────────────────────────────────────────────────────────────

def _analyze(content: str, path: str = "mod.py") -> FileAnalysis | None:
    return ProjectAnalyzer().analyze_file(path, content)


# ─────────────────────────────────────────────────────────────────────
# Functions
# ─────────────────────────────────────────────────────────────────────

def test_simple_file_with_one_function() -> None:
    analysis = _analyze("def foo():\n    return 1\n")

    assert analysis is not None
    assert analysis.functions == (
        FunctionInfo(name="foo", lineno=1, args=(), returns=None, docstring=None),
    )
    assert analysis.classes == ()
    assert analysis.imports == ()
    assert analysis.module_doc is None


def test_function_with_args_and_type_hints() -> None:
    analysis = _analyze(
        "def add(a: int, b: int = 0, *, c: str) -> int:\n"
        "    return a + b\n"
    )

    assert analysis is not None
    (fn,) = analysis.functions
    assert fn.args == ("a", "b", "c")
    assert fn.returns == "int"


def test_function_with_docstring() -> None:
    analysis = _analyze('def foo():\n    """Doc."""\n    return 1\n')

    assert analysis is not None
    (fn,) = analysis.functions
    assert fn.docstring == "Doc."


# ─────────────────────────────────────────────────────────────────────
# Classes
# ─────────────────────────────────────────────────────────────────────

def test_class_with_methods() -> None:
    analysis = _analyze(
        "class Foo(Base, mixin.Mixin):\n"
        '    """A class."""\n'
        "    def a(self):\n"
        "        pass\n"
        "    def b(self, x):\n"
        "        return x\n"
    )

    assert analysis is not None
    (cls,) = analysis.classes
    assert isinstance(cls, ClassInfo)
    assert cls.name == "Foo"
    assert cls.bases == ("Base", "mixin.Mixin")
    assert cls.docstring == "A class."
    assert [m.name for m in cls.methods] == ["a", "b"]
    assert cls.methods[0].args == ("self",)
    assert cls.methods[1].args == ("self", "x")


# ─────────────────────────────────────────────────────────────────────
# Module docstring
# ─────────────────────────────────────────────────────────────────────

def test_module_docstring_extracted() -> None:
    analysis = _analyze('"""Module doc."""\nx = 1\n')

    assert analysis is not None
    assert analysis.module_doc == "Module doc."


# ─────────────────────────────────────────────────────────────────────
# Imports
# ─────────────────────────────────────────────────────────────────────

def test_import_statement() -> None:
    analysis = _analyze("import os\nimport a.b as c\n")

    assert analysis is not None
    assert analysis.imports == (
        ImportInfo(module="os", names=(), lineno=1),
        ImportInfo(module="a.b", names=(), lineno=2),
    )


def test_from_import_statement() -> None:
    analysis = _analyze("from x import y, z\n")

    assert analysis is not None
    (imp,) = analysis.imports
    assert imp.module == "x"
    assert imp.names == ("y", "z")


# ─────────────────────────────────────────────────────────────────────
# Robustness
# ─────────────────────────────────────────────────────────────────────

def test_syntax_error_returns_none() -> None:
    assert _analyze("def (:\n") is None


def test_non_python_returns_none() -> None:
    assert _analyze("const x = 1;\n", path="mod.ts") is None


def test_analyze_files_skips_non_python_and_errors(tmp_path: Path) -> None:
    (tmp_path / "good.py").write_text("x = 1\n", encoding="utf-8")
    (tmp_path / "bad.py").write_text("def (:\n", encoding="utf-8")
    (tmp_path / "mod.ts").write_text("const x = 1;\n", encoding="utf-8")

    scanned = [
        ScannedFile(path=str(tmp_path / "good.py"), extension=".py",
                    size_bytes=6, language="python"),
        ScannedFile(path=str(tmp_path / "bad.py"), extension=".py",
                    size_bytes=7, language="python"),
        ScannedFile(path=str(tmp_path / "mod.ts"), extension=".ts",
                    size_bytes=13, language="typescript"),
    ]

    analyses = ProjectAnalyzer().analyze_files(scanned)

    assert [Path(a.path).name for a in analyses] == ["good.py"]


# ─────────────────────────────────────────────────────────────────────
# Immutability
# ─────────────────────────────────────────────────────────────────────

@pytest.mark.parametrize(
    "cls_name",
    ["FileAnalysis", "FunctionInfo", "ClassInfo", "ImportInfo"],
)
def test_dataclasses_are_frozen(cls_name: str) -> None:
    import forgecode.core.indexer.analyzer as mod

    cls = getattr(mod, cls_name)
    # All four are declared with frozen=True: verify via dataclasses API.
    assert dataclasses.is_dataclass(cls)
    params = cls.__dataclass_params__  # type: ignore[attr-defined]
    assert params.frozen is True

def test_from_import_level_is_extracted() -> None:
    analysis = _analyze(
        "from . import a\n"
        "from .mod import b\n"
        "from ..pkg import c\n"
        "from x import d\n"
    )

    assert analysis is not None
    levels = [(imp.module, imp.level) for imp in analysis.imports]
    assert levels == [
        ("", 1),
        ("mod", 1),
        ("pkg", 2),
        ("x", 0),
    ]
