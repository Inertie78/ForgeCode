# tests/tools/system/run_tests/test_run_tests_file.py

"""Tests for run_tests accepting both files and directories."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from forgecode.tools.base_tool import Tool, ToolResult
from forgecode.tools.system.run_tests.sandbox import resolve_test_path


class _FakeSandbox:
    def __init__(self, root: Path):
        self.root = root

    def resolve(self, path: str) -> Path:
        return (self.root / path).resolve()


class _FakeTool(Tool):
    """Minimal Tool subclass with an injected sandbox.

    Inherits from ``Tool`` to satisfy the type checker; implements
    ``run`` as a no-op (only ``get_sandbox`` is exercised).
    """

    name = "fake_tool"
    description = "Fake tool for run_tests tests"

    def __init__(self, sandbox: _FakeSandbox):
        super().__init__(context=None)
        self._fake_sandbox = sandbox

    def get_sandbox(self):
        return self._fake_sandbox

    async def run(self, **kwargs: Any) -> ToolResult:
        """No-op: only ``get_sandbox`` is used in the tests."""
        raise NotImplementedError(
            "_FakeTool.run is not used in run_tests tests"
        )


def _make_tool(tmp_path: Path) -> _FakeTool:
    return _FakeTool(_FakeSandbox(tmp_path))


def test_resolve_test_path_accepts_file(tmp_path):
    """Un fichier de test valide → accepté."""
    (tmp_path / "test_foo.py").write_text("def test_ok(): pass\n")
    tool = _make_tool(tmp_path)

    result = resolve_test_path(tool, "test_foo.py")

    assert isinstance(result, Path)
    assert result.name == "test_foo.py"
    assert result.is_file()


def test_resolve_test_path_accepts_directory(tmp_path):
    """Un répertoire de tests valide → accepté."""
    (tmp_path / "tests").mkdir()
    tool = _make_tool(tmp_path)

    result = resolve_test_path(tool, "tests")

    assert isinstance(result, Path)
    assert result.name == "tests"
    assert result.is_dir()


def test_resolve_test_path_rejects_missing(tmp_path):
    """Un chemin inexistant → refusé."""
    tool = _make_tool(tmp_path)

    result = resolve_test_path(tool, "does_not_exist.py")

    assert not isinstance(result, Path)
    assert result.success is False
    assert result.error is not None
    assert "not found" in result.error.lower()


def test_resolve_test_path_rejects_sandbox_escape(tmp_path):
    """Un chemin hors sandbox → refusé."""
    tool = _make_tool(tmp_path)

    result = resolve_test_path(tool, "../escape.py")

    assert not isinstance(result, Path)
