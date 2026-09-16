# tests/agents/orchestrator/executor/snapshot/test_rollbacker.py

"""Tests pour snapshot/rollbacker.py."""

from __future__ import annotations

from pathlib import Path
from unittest.mock import MagicMock

import pytest

from agents.orchestrator.executor.snapshot.rollbacker import (
    rollback_workspace,
)
from agents.orchestrator.executor.snapshot.snapshotter import (
    snapshot_workspace,
)


class TestRollback:
    def test_rollback_restores_content(self, tmp_path: Path):
        (tmp_path / "a.py").write_text("original")
        
        ctx = MagicMock()
        ctx.workspace_root = str(tmp_path)
        
        snapshot = snapshot_workspace(ctx)
        
        # Modifier le fichier
        (tmp_path / "a.py").write_text("modified")
        
        # Rollback
        rollback_workspace(snapshot, ctx)
        
        assert (tmp_path / "a.py").read_text() == "original"
    
    def test_rollback_removes_created_files(self, tmp_path: Path):
        (tmp_path / "a.py").write_text("original")
        
        ctx = MagicMock()
        ctx.workspace_root = str(tmp_path)
        
        snapshot = snapshot_workspace(ctx)
        
        # Créer un nouveau fichier
        (tmp_path / "new.py").write_text("created")
        
        # Rollback
        rollback_workspace(snapshot, ctx)
        
        assert not (tmp_path / "new.py").exists()
    
    def test_rollback_ignores_git(self, tmp_path: Path):
        git_dir = tmp_path / ".git"
        git_dir.mkdir()
        (git_dir / "config").write_text("original")
        
        ctx = MagicMock()
        ctx.workspace_root = str(tmp_path)
        
        snapshot = snapshot_workspace(ctx)
        
        # Modifier .git/config
        (git_dir / "config").write_text("modified")
        
        # Rollback
        rollback_workspace(snapshot, ctx)
        
        # .git ne doit PAS être restauré
        assert (git_dir / "config").read_text() == "modified"
    
    def test_no_workspace_root(self):
        ctx = MagicMock()
        ctx.workspace_root = None
        
        assert rollback_workspace({}, ctx) is False
    
    def test_empty_snapshot_removes_everything(self, tmp_path: Path):
        (tmp_path / "a.py").write_text("content")
        
        ctx = MagicMock()
        ctx.workspace_root = str(tmp_path)
        
        # Snapshot vide + rollback
        rollback_workspace({}, ctx)
        
        assert not (tmp_path / "a.py").exists()