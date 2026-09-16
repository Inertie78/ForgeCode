# tests/agents/orchestrator/executor/snapshot/test_snapshotter.py

"""Tests pour snapshot/snapshotter.py."""

from __future__ import annotations

from pathlib import Path
from unittest.mock import MagicMock

import pytest

from agents.orchestrator.executor.snapshot.snapshotter import (
    snapshot_workspace,
)


class TestSnapshotWorkspace:
    def test_snapshot_empty_workspace(self, tmp_path: Path):
        ctx = MagicMock()
        ctx.workspace_root = str(tmp_path)
        
        snapshot = snapshot_workspace(ctx)
        
        assert snapshot == {}
    
    def test_snapshot_with_files(self, tmp_path: Path):
        (tmp_path / "a.py").write_text("hello")
        (tmp_path / "b.py").write_text("world")
        
        ctx = MagicMock()
        ctx.workspace_root = str(tmp_path)
        
        snapshot = snapshot_workspace(ctx)
        
        assert len(snapshot) == 2
    
    def test_snapshot_ignores_git(self, tmp_path: Path):
        git_dir = tmp_path / ".git"
        git_dir.mkdir()
        (git_dir / "config").write_text("gitconfig")
        (tmp_path / "a.py").write_text("hello")
        
        ctx = MagicMock()
        ctx.workspace_root = str(tmp_path)
        
        snapshot = snapshot_workspace(ctx)
        
        assert len(snapshot) == 1
    
    def test_snapshot_ignores_symlinks(self, tmp_path: Path):
        real_file = tmp_path / "real.py"
        real_file.write_text("content")
        
        link_file = tmp_path / "link.py"
        try:
            link_file.symlink_to(real_file)
        except OSError:
            pytest.skip("Symlinks not supported")
        
        ctx = MagicMock()
        ctx.workspace_root = str(tmp_path)
        
        snapshot = snapshot_workspace(ctx)
        
        # Seul real.py doit être présent
        assert len(snapshot) == 1
    
    def test_no_workspace_root(self):
        ctx = MagicMock()
        ctx.workspace_root = None
        
        assert snapshot_workspace(ctx) == {}
    
    def test_nonexistent_workspace(self):
        ctx = MagicMock()
        ctx.workspace_root = "/nonexistent/path/xyz"
        
        assert snapshot_workspace(ctx) == {}
    
    def test_workspace_is_file(self, tmp_path: Path):
        file_path = tmp_path / "file.txt"
        file_path.write_text("x")
        
        ctx = MagicMock()
        ctx.workspace_root = str(file_path)
        
        assert snapshot_workspace(ctx) == {}