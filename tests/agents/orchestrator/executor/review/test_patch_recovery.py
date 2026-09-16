# tests/agents/orchestrator/executor/review/test_patch_recovery.py

"""Tests pour review/patch_recovery.py."""

from __future__ import annotations

from pathlib import Path
from unittest.mock import MagicMock

import pytest

from agents.orchestrator.executor.review.patch_recovery import (
    ensure_patch_from_workspace,
    find_last_write_file,
    find_most_recent_python_file,
    is_no_change_rejection,
    should_auto_approve_write_file,
)


class TestIsNoChangeRejection:
    @pytest.mark.parametrize("issues", [
        ["no code changes detected"],
        ["No changes found"],
        ["patch does not contain modifications"],
        ["no modifications"],
        ["no patch"],
    ])
    def test_no_change(self, issues):
        assert is_no_change_rejection(issues) is True
    
    @pytest.mark.parametrize("issues", [
        [],
        ["some other issue"],
        ["syntax error"],
    ])
    def test_other(self, issues):
        assert is_no_change_rejection(issues) is False


class TestEnsurePatchFromWorkspace:
    def test_generates_patch(self, tmp_path: Path):
        (tmp_path / "a.py").write_text("content")
        
        ctx = MagicMock()
        ctx.workspace_root = str(tmp_path)
        ctx.metadata = {}
        
        result = ensure_patch_from_workspace(ctx, "a.py")
        
        assert result is True
        assert "patch" in ctx.metadata
        assert ctx.metadata["patch"]["path"] == "a.py"
    
    def test_file_not_exists(self, tmp_path: Path):
        ctx = MagicMock()
        ctx.workspace_root = str(tmp_path)
        ctx.metadata = {}
        
        result = ensure_patch_from_workspace(ctx, "nonexistent.py")
        
        assert result is False
    
    def test_existing_patch_not_overwritten(self, tmp_path: Path):
        (tmp_path / "a.py").write_text("content")
        
        ctx = MagicMock()
        ctx.workspace_root = str(tmp_path)
        ctx.metadata = {"patch": {"path": "existing"}}
        
        result = ensure_patch_from_workspace(ctx, "a.py")
        
        assert result is True
        assert ctx.metadata["patch"]["path"] == "existing"


class TestFindLastWriteFile:
    def test_from_last_write_file(self):
        ctx = MagicMock()
        ctx.metadata = {
            "last_write_file": {"path": "written.py"},
        }
        assert find_last_write_file(ctx) == "written.py"
    
    def test_from_last_step(self):
        ctx = MagicMock()
        ctx.metadata = {}
        ctx.last_step = {"path": "step.py"}
        assert find_last_write_file(ctx) == "step.py"
    
    def test_from_patch(self):
        ctx = MagicMock()
        ctx.metadata = {"patch": {"path": "patch.py"}}
        ctx.last_step = None
        assert find_last_write_file(ctx) == "patch.py"
    
    def test_nothing(self):
        ctx = MagicMock()
        ctx.metadata = {}
        ctx.last_step = {}
        assert find_last_write_file(ctx) is None


class TestFindMostRecentPythonFile:
    def test_finds_recent(self, tmp_path: Path):
        import time
        
        old = tmp_path / "old.py"
        old.write_text("old")
        time.sleep(0.01)
        
        new = tmp_path / "new.py"
        new.write_text("new")
        
        ctx = MagicMock()
        ctx.workspace_root = str(tmp_path)
        
        result = find_most_recent_python_file(ctx)
        
        assert result == "new.py"
    
    def test_no_python_files(self, tmp_path: Path):
        (tmp_path / "readme.txt").write_text("x")
        
        ctx = MagicMock()
        ctx.workspace_root = str(tmp_path)
        
        assert find_most_recent_python_file(ctx) is None


class TestShouldAutoApproveWriteFile:
    def test_write_file(self):
        ctx = MagicMock()
        ctx.last_step = {"tool": "write_file"}
        assert should_auto_approve_write_file(ctx) is True
    
    def test_other_tool(self):
        ctx = MagicMock()
        ctx.last_step = {"tool": "edit_file"}
        assert should_auto_approve_write_file(ctx) is False
    
    def test_no_last_step(self):
        ctx = MagicMock()
        ctx.last_step = None
        assert should_auto_approve_write_file(ctx) is False