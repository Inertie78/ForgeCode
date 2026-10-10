# tests/tools/system/auto_refactor/test_tool.py

"""Tests du tool AutoRefactorTool."""

# pylint: disable=redefined-outer-name  # fixtures pytest
# pylint: disable=import-outside-toplevel

from __future__ import annotations

import ast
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


# ============================================================================
# SOURCES DE TEST
# ============================================================================


# Source complexe splittable (rank C, 3 guards + 5 statements phase 2)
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
        """Fonction simple → aucun changement."""
        (tmp_path / "a.py").write_text(SIMPLE_SOURCE)
        result = await tool_with_sandbox.run(path="a.py")
        assert result.success is True
        assert result.output == SIMPLE_SOURCE
        assert result.metadata["changed"] is False
        assert result.metadata["split_count"] == 0
        assert result.metadata["normalized"] is False

    @pytest.mark.asyncio
    async def test_complex_but_not_splittable(self, tool_with_sandbox, tmp_path):
        """Complexe mais sans guards → pas de changement."""
        # Source sans indentation parasite (string concaténée)
        source = (
            "def f(x):\n"
            '    """Complex but no guards."""\n'
            "    total = 0\n"
            "    for i in range(10):\n"
            "        if i % 2 == 0:\n"
            "            total += i\n"
            "    if total > 100:\n"
            '        return "big"\n'
            "    if total > 50:\n"
            '        return "medium"\n'
            "    if total > 20:\n"
            '        return "small"\n'
            "    if total > 10:\n"
            '        return "tiny"\n'
            "    if total == 0:\n"
            '        return "zero"\n'
            "    if total < 0:\n"
            '        return "neg"\n'
            '    return "other"\n'
        )
        (tmp_path / "a.py").write_text(source)
        result = await tool_with_sandbox.run(path="a.py")
        assert result.success is True
        assert result.metadata["changed"] is False
        assert result.metadata["split_count"] == 0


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

    @pytest.mark.asyncio
    async def test_normalizes_superfluous_parens(self, tool_with_sandbox, tmp_path):
        """Les parenthèses superflues sont nettoyées (normalize=True)."""
        source = (
            'def foo():\n'
            '    """Simple function."""\n'
            "    if True:\n"
            "        return (42)\n"
            "    return (0)\n"
        )
        (tmp_path / "a.py").write_text(source)

        # ⚠️ normalize=True requis (défaut = False pour idempotence)
        result = await tool_with_sandbox.run(path="a.py", normalize=True)

        assert result.success is True
        assert result.output is not None
        assert "return (42)" not in result.output
        assert "return 42" in result.output
        assert result.metadata["normalized"] is True

    @pytest.mark.asyncio
    async def test_recursive_split(self, tool_with_sandbox, tmp_path):
        """
        Le split récursif itère jusqu'à stabilité.

        Note : utilise COMPLEX_SOURCE (déjà splittable).
        """
        (tmp_path / "a.py").write_text(COMPLEX_SOURCE)
        result = await tool_with_sandbox.run(path="a.py")

        assert result.success is True
        assert result.output is not None
        assert result.metadata["split_count"] >= 1
        assert "iterations" in result.metadata
        assert result.metadata["iterations"] >= 1

    @pytest.mark.asyncio
    async def test_idempotent(self, tool_with_sandbox, tmp_path):
        """
        Le tool est idempotent : refaire un run ne change plus rien.
        """
        (tmp_path / "a.py").write_text(COMPLEX_SOURCE)

        # Run 1 : split
        result1 = await tool_with_sandbox.run(path="a.py")
        assert result1.success is True
        assert result1.output is not None
        assert result1.metadata["changed"] is True

        # Écrire le résultat et refaire un run
        (tmp_path / "a.py").write_text(result1.output)
        result2 = await tool_with_sandbox.run(path="a.py")

        # Run 2 : le résultat doit être identique
        assert result2.success is True
        assert result2.output == result1.output
        assert result2.metadata["changed"] is False

    @pytest.mark.asyncio
    async def test_normalize_only_no_split_marks_changed(
        self, tool_with_sandbox, tmp_path
    ):
        """#30-bis : normalize=True sans split doit marquer changed=True.

        Corner case : le fichier n'a AUCUNE fonction complexe à splitter,
        mais contient des parenthèses superflues. La normalisation seule
        doit produire changed=True pour que le handler écrive le fichier.
        """
        source = "x = (True)\ny = (False)\n"
        (tmp_path / "a.py").write_text(source)

        result = await tool_with_sandbox.run(path="a.py", normalize=True)

        assert result.success is True
        assert result.metadata["normalized"] is True
        assert result.metadata["changed"] is True, (
            "changed doit être True si la normalisation a modifié le contenu"
        )
        assert "= (True)" not in result.output
        assert "= (False)" not in result.output
