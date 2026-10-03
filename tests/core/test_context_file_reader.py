# tests/core/test_context_file_reader.py

import os
import tempfile
from pathlib import Path

import pytest

from forgecode.core.context.file_reader import ContextFileReader
from forgecode.core.exceptions import SandboxError
from forgecode.sandbox.manager import SandboxManager


class TestLegacyMode:
    """Mode legacy : pas de sandbox fournie → comportement actuel préservé."""

    def test_read_absolute_path(self, tmp_path: Path):
        f = tmp_path / "hello.txt"
        f.write_text("hello")
        reader = ContextFileReader()
        assert reader.read(str(f)) == "hello"

    def test_read_with_workspace_root_only(self, tmp_path: Path):
        f = tmp_path / "hello.txt"
        f.write_text("hello")
        reader = ContextFileReader(workspace_root=str(tmp_path))
        assert reader.read("hello.txt") == "hello"

    def test_missing_file_returns_empty(self):
        reader = ContextFileReader()
        assert reader.read("/nonexistent/xyz") == ""


class TestSandboxMode:
    """Mode sandbox : toute lecture passe par SandboxManager.resolve()."""

    def test_read_inside_sandbox(self, tmp_path: Path):
        (tmp_path / "a.py").write_text("x = 1")
        sandbox = SandboxManager(str(tmp_path))
        reader = ContextFileReader(sandbox=sandbox)
        assert reader.read("a.py") == "x = 1"

    def test_path_traversal_blocked(self, tmp_path: Path):
        sandbox = SandboxManager(str(tmp_path))
        reader = ContextFileReader(sandbox=sandbox)
        with pytest.raises(SandboxError):
            reader.read("../../etc/passwd")

    def test_protected_dir_blocked(self, tmp_path: Path):
        (tmp_path / ".git").mkdir()
        (tmp_path / ".git" / "config").write_text("secret")
        sandbox = SandboxManager(str(tmp_path))
        reader = ContextFileReader(sandbox=sandbox)
        with pytest.raises(SandboxError):
            reader.read(".git/config")

    def test_sandbox_takes_precedence_over_workspace_root(self, tmp_path: Path):
        # workspace_root pointe ailleurs → sandbox doit gagner
        sandbox_dir = tmp_path / "sandbox"
        sandbox_dir.mkdir()
        (sandbox_dir / "a.py").write_text("from sandbox")
        other_dir = tmp_path / "other"
        other_dir.mkdir()
        (other_dir / "a.py").write_text("from other")

        sandbox = SandboxManager(str(sandbox_dir))
        reader = ContextFileReader(workspace_root=str(other_dir), sandbox=sandbox)
        assert reader.read("a.py") == "from sandbox"
