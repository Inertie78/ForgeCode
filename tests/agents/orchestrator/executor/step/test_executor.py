# tests/agents/orchestrator/executor/step/test_executor.py

"""Tests pour step/executor.py."""

from __future__ import annotations

from pathlib import Path
from unittest.mock import AsyncMock, MagicMock

import pytest

from agents.orchestrator.executor.step.executor import (
    execute_step,
)


# ---------------------------------------------------------------------------
# FIXTURES
# ---------------------------------------------------------------------------

@pytest.fixture
def mock_ctx(tmp_path: Path):
    ctx = MagicMock()
    ctx.metadata = {}
    ctx.last_result = None
    ctx.last_step = None
    ctx.workspace_root = str(tmp_path)
    return ctx


@pytest.fixture
def mock_exec_ctx():
    exec_ctx = MagicMock()
    exec_ctx.meta = {"timeline": []}
    return exec_ctx


@pytest.fixture
def mock_dispatcher():
    dispatcher = MagicMock()
    dispatcher.dispatch = AsyncMock(return_value={"success": True})
    return dispatcher


@pytest.fixture
def mock_orch():
    return MagicMock()


# ---------------------------------------------------------------------------
# BASIC EXECUTION
# ---------------------------------------------------------------------------

class TestBasicExecution:
    @pytest.mark.asyncio
    async def test_dispatch_called(
        self,
        mock_orch,
        mock_dispatcher,
        mock_ctx,
        mock_exec_ctx,
    ):
        step = {"type": "read", "path": "file.py"}
        
        result = await execute_step(
            mock_orch,
            mock_dispatcher,
            mock_ctx,
            step,
            mock_exec_ctx,
        )
        
        assert result == {"success": True}
        assert mock_dispatcher.dispatch.called
    
    @pytest.mark.asyncio
    async def test_last_step_stored(
        self,
        mock_orch,
        mock_dispatcher,
        mock_ctx,
        mock_exec_ctx,
    ):
        step = {"type": "read", "path": "file.py"}
        
        await execute_step(
            mock_orch,
            mock_dispatcher,
            mock_ctx,
            step,
            mock_exec_ctx,
        )
        
        assert mock_ctx.last_step == step
    
    @pytest.mark.asyncio
    async def test_invalid_step_raises(
        self,
        mock_orch,
        mock_dispatcher,
        mock_ctx,
        mock_exec_ctx,
    ):
        with pytest.raises(TypeError):
            await execute_step(
                mock_orch,
                mock_dispatcher,
                mock_ctx,
                "not a dict",  # type: ignore
                mock_exec_ctx,
            )


# ---------------------------------------------------------------------------
# ANALYSIS METADATA
# ---------------------------------------------------------------------------

class TestAnalysisMetadata:
    @pytest.mark.asyncio
    async def test_analysis_step_stores_content(
        self,
        mock_orch,
        mock_dispatcher,
        mock_ctx,
        mock_exec_ctx,
    ):
        step = {
            "type": "analysis",
            "content": "This is the analysis content",
        }
        
        await execute_step(
            mock_orch,
            mock_dispatcher,
            mock_ctx,
            step,
            mock_exec_ctx,
        )
        
        assert mock_ctx.metadata["analysis"]["step_content"] == (
            "This is the analysis content"
        )


# ---------------------------------------------------------------------------
# REVIEW PRE-GENERATION
# ---------------------------------------------------------------------------

class TestReviewPreGeneration:
    @pytest.mark.asyncio
    async def test_pre_generates_patch(
        self, mock_orch, mock_dispatcher, mock_ctx, mock_exec_ctx, tmp_path,
    ):
        test_file = tmp_path / "test.py"
        test_file.write_text("print('hello')")
        
        # 👇 UTILISER metadata (pas last_step, qui sera écrasé)
        mock_ctx.metadata["last_write_file"] = {"path": "test.py"}
        
        step = {"type": "review"}
        
        await execute_step(
            mock_orch, mock_dispatcher, mock_ctx, step, mock_exec_ctx,
        )
        
        assert "patch" in mock_ctx.metadata
        assert mock_ctx.metadata["patch"]["path"] == "test.py"
        
    @pytest.mark.asyncio
    async def test_does_not_overwrite_existing_patch(
        self,
        mock_orch,
        mock_dispatcher,
        mock_ctx,
        mock_exec_ctx,
        tmp_path,
    ):
        test_file = tmp_path / "test.py"
        test_file.write_text("content")
        
        mock_ctx.metadata["patch"] = {"path": "existing.py"}
        mock_ctx.last_step = {"path": "test.py"}
        
        step = {"type": "review"}
        
        await execute_step(
            mock_orch,
            mock_dispatcher,
            mock_ctx,
            step,
            mock_exec_ctx,
        )
        
        # Le patch existant ne doit pas être écrasé
        assert mock_ctx.metadata["patch"]["path"] == "existing.py"


# ---------------------------------------------------------------------------
# PATCH DESERIALIZATION
# ---------------------------------------------------------------------------

class TestPatchDeserialization:
    @pytest.mark.asyncio
    async def test_deserializes_json_string(
        self,
        mock_orch,
        mock_dispatcher,
        mock_ctx,
        mock_exec_ctx,
    ):
        import json
        
        mock_ctx.metadata["patch"] = json.dumps({
            "path": "test.py",
            "new_content": "content",
        })
        
        step = {"type": "read"}
        
        await execute_step(
            mock_orch,
            mock_dispatcher,
            mock_ctx,
            step,
            mock_exec_ctx,
        )
        
        # Le patch doit être désérialisé
        assert isinstance(mock_ctx.metadata["patch"], dict)