# tests/tools/system/auto_refactor/test_tool.py

"""Tests du tool AutoRefactorTool."""

# pylint: disable=redefined-outer-name  # fixtures pytest
# pylint: disable=import-outside-toplevel

from __future__ import annotations

from pathlib import Path

import pytest

from forgecode.tools.system.auto_refactor import AutoRefactorTool

# ============================================================================
# FIXTURES
# ============================================================================


@pytest.fixture
def fake_sandbox(tmp_path: Path):
    """Sandbox minimale."""

    class _Sandbox:
        root = tmp_path

        def resolve(self, path: str) -> Path:
            return (tmp_path / path).resolve()

    return _Sandbox()


@pytest.fixture
def tool_with_sandbox(fake_sandbox):
    """Tool avec sandbox."""

    class _Ctx:
        sandbox = fake_sandbox
        registry = None
        workspace_root = None

    return AutoRefactorTool(context=_Ctx())  # type: ignore[arg-type]


COMPLEX_SOURCE = '''class User:
    """A user."""

    def is_valid(self) -> bool:
        """Check email validity."""
        if self.email is None:
            return False
        if "@" not in self.email:
            return False
        if len(self.email) < 5:
            return False
        parts = self.email.split("@")
        if len(parts) != 2:
            return False
        local, domain = parts
        if not local:
            return False
        if not domain:
            return False
        if "." not in domain:
            return False
        if domain.startswith(".") or domain.endswith("."):
            return False
        if not self.name or len(self.name.strip()) < 2:
            return False
        if not self.active and self.name.lower() == "root":
            return False
        return True
'''


SIMPLE_SOURCE = '''def add(a: int, b: int) -> int:
    """Add two numbers."""
    return a + b
'''


# ============================================================================
# ERREURS
# ============================================================================


class TestErrors:
    @pytest.mark.asyncio
    async def test_sandbox_missing(self):
        tool = AutoRefactorTool(context=None)
        result = await tool.run(path="foo.py")
        assert result.success is False
        assert result.error is not None
        assert "sandbox" in result.error.lower()

    @pytest.mark.asyncio
    async def test_invalid_args(self, tool_with_sandbox):
        result = await tool_with_sandbox.run(max_rank="C")
        assert result.success is False
        assert result.error is not None
        assert "Invalid arguments" in result.error

    @pytest.mark.asyncio
    async def test_file_missing(self, tool_with_sandbox):
        result = await tool_with_sandbox.run(path="missing.py")
        assert result.success is False
        assert result.error is not None
        assert "does not exist" in result.error

    @pytest.mark.asyncio
    async def test_path_is_directory(self, tool_with_sandbox, tmp_path):
        (tmp_path / "subdir").mkdir()
        result = await tool_with_sandbox.run(path="subdir")
        assert result.success is False
        assert result.error is not None
        assert "not a file" in result.error


# ============================================================================
# CAS SIMPLE (pas de refactoring)
# ============================================================================


class TestNoChange:
    @pytest.mark.asyncio
    async def test_simple_file_unchanged(self, tool_with_sandbox, tmp_path):
        (tmp_path / "a.py").write_text(SIMPLE_SOURCE)
        result = await tool_with_sandbox.run(path="a.py")
        assert result.success is True
        assert result.output == SIMPLE_SOURCE
        assert result.metadata["changed"] is False
        assert result.metadata["split_count"] == 0

    @pytest.mark.asyncio
    async def test_complex_but_not_splittable(self, tool_with_sandbox, tmp_path):
        """Complexe mais sans guards → pas de changement."""
        source = '''
def f(x):
    """Complex but no guards."""
    total = 0
    for i in range(10):
        if i % 2 == 0:
            total += i
    if total > 100:
        return "big"
    if total > 50:
        return "medium"
    if total > 20:
        return "small"
    if total > 10:
        return "tiny"
    if total == 0:
        return "zero"
    if total < 0:
        return "neg"
    return "other"
'''
        (tmp_path / "a.py").write_text(source)
        result = await tool_with_sandbox.run(path="a.py")
        assert result.success is True
        assert result.metadata["changed"] is False


# ============================================================================
# CAS RÉEL (refactoring appliqué)
# ============================================================================


class TestRefactor:
    @pytest.mark.asyncio
    async def test_splittable_function(self, tool_with_sandbox, tmp_path):
        (tmp_path / "a.py").write_text(COMPLEX_SOURCE)
        result = await tool_with_sandbox.run(path="a.py")

        assert result.success is True
        assert result.output is not None
        assert result.metadata["changed"] is True
        assert result.metadata["split_count"] >= 1

        # Le nouveau code contient le helper
        assert "def _is_valid_check(self)" in result.output
        # Et l'appel du helper
        assert "return self._is_valid_check()" in result.output

    @pytest.mark.asyncio
    async def test_result_is_valid_python(self, tool_with_sandbox, tmp_path):
        (tmp_path / "a.py").write_text(COMPLEX_SOURCE)
        result = await tool_with_sandbox.run(path="a.py")

        assert result.success is True
        assert result.output is not None

        # Valider que le résultat est du Python valide
        import ast  # pylint: disable=import-outside-toplevel
        ast.parse(result.output)

    @pytest.mark.asyncio
    async def test_metadata_contains_splits(self, tool_with_sandbox, tmp_path):
        (tmp_path / "a.py").write_text(COMPLEX_SOURCE)
        result = await tool_with_sandbox.run(path="a.py")

        assert result.success is True
        assert "splits" in result.metadata
        splits = result.metadata["splits"]
        assert len(splits) >= 1
        assert splits[0]["qualname"] == "User.is_valid"
