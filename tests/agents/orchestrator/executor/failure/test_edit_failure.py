# tests/agents/orchestrator/executor/failure/test_edit_failure.py

"""Tests pour failure/edit_failure.py."""

from __future__ import annotations

from pathlib import Path
from unittest.mock import MagicMock

import pytest

from agents.orchestrator.executor.failure.edit_failure import (
    handle_edit_failure,
)
from agents.orchestrator.executor.snapshot.snapshotter import (
    snapshot_workspace,
)


class TestHandleEditFailure:
    @pytest.mark.asyncio
    async def test_basic_failure(self, tmp_path: Path):
        ctx = MagicMock()
        ctx.workspace_root = str(tmp_path)
        ctx.metadata = {}
        
        exec_ctx = MagicMock()
        exec_ctx.meta = {"timeline": [], "errors_detected": 0}
        
        snapshot = snapshot_workspace(ctx)
        
        result, meta = await handle_edit_failure(
            result={"success": False, "error": "patch failed"},
            ctx=ctx,
            exec_ctx=exec_ctx,
            snapshot=snapshot,
        )
        
        assert result["success"] is False
        assert result["error_type"] == "edit_failed"
        assert result["execution_stopped"] is True
    
    @pytest.mark.asyncio
    async def test_rollback_called(self, tmp_path: Path):
        (tmp_path / "a.py").write_text("original")
        
        ctx = MagicMock()
        ctx.workspace_root = str(tmp_path)
        ctx.metadata = {}
        
        exec_ctx = MagicMock()
        exec_ctx.meta = {"timeline": [], "errors_detected": 0}
        
        snapshot = snapshot_workspace(ctx)
        
        # Modifier le fichier
        (tmp_path / "a.py").write_text("modified")
        
        await handle_edit_failure(
            result={"success": False},
            ctx=ctx,
            exec_ctx=exec_ctx,
            snapshot=snapshot,
        )
        
        # Le fichier doit être restauré
        assert (tmp_path / "a.py").read_text() == "original"
    
    @pytest.mark.asyncio
    async def test_meta_updated(self, tmp_path: Path):
        ctx = MagicMock()
        ctx.workspace_root = str(tmp_path)
        ctx.metadata = {}
        
        exec_ctx = MagicMock()
        exec_ctx.meta = {"timeline": [], "errors_detected": 0}
        
        snapshot = snapshot_workspace(ctx)
        
        await handle_edit_failure(
            result={"success": False},
            ctx=ctx,
            exec_ctx=exec_ctx,
            snapshot=snapshot,
        )
        
        assert exec_ctx.meta["edit_failed"] is True
        assert exec_ctx.meta["errors_detected"] == 1