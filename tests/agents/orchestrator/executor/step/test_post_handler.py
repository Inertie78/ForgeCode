# tests/agents/orchestrator/executor/step/test_post_handler.py

"""Tests pour step/post_handler.py."""

from __future__ import annotations

from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from agents.orchestrator.executor.step.post_handler import (
    handle_post_step,
)


# ---------------------------------------------------------------------------
# FIXTURES
# ---------------------------------------------------------------------------

@pytest.fixture
def mock_run_controlled():
    async def _run(orch, coro):
        return await coro
    return _run


@pytest.fixture
def mock_orch():
    return MagicMock()


@pytest.fixture
def mock_ctx():
    ctx = MagicMock()
    ctx.metadata = {}
    ctx.last_result = None
    ctx.last_step = None
    return ctx


@pytest.fixture
def mock_exec_ctx():
    exec_ctx = MagicMock()
    exec_ctx.meta = {"timeline": []}
    return exec_ctx


# ---------------------------------------------------------------------------
# UNKNOWN STEP TYPE
# ---------------------------------------------------------------------------

class TestUnknownStepType:
    @pytest.mark.asyncio
    async def test_unknown_returns_none(
        self,
        mock_orch,
        mock_ctx,
        mock_exec_ctx,
        mock_run_controlled,
    ):
        result = await handle_post_step(
            "unknown_type",
            {"success": True},
            mock_orch,
            mock_ctx,
            mock_exec_ctx,
            mock_run_controlled,
        )
        
        assert result is None


# ---------------------------------------------------------------------------
# FINISH STEP
# ---------------------------------------------------------------------------

class TestFinishStep:
    @pytest.mark.asyncio
    async def test_finish_returns_result(
        self,
        mock_orch,
        mock_ctx,
        mock_exec_ctx,
        mock_run_controlled,
    ):
        with patch(
            "agents.orchestrator.executor.step.post_handler.log_finish"
        ):
            result = await handle_post_step(
                "finish",
                "Done.",
                mock_orch,
                mock_ctx,
                mock_exec_ctx,
                mock_run_controlled,
            )
        
        assert result is not None
        assert result[0] == "Done."


# ---------------------------------------------------------------------------
# LIST STEP
# ---------------------------------------------------------------------------

class TestListStep:
    @pytest.mark.asyncio
    async def test_list_returns_none(
        self,
        mock_orch,
        mock_ctx,
        mock_exec_ctx,
        mock_run_controlled,
    ):
        result = await handle_post_step(
            "list",
            {"success": True, "files": ["a.py", "b.py"]},
            mock_orch,
            mock_ctx,
            mock_exec_ctx,
            mock_run_controlled,
        )
        
        assert result is None
    
    @pytest.mark.asyncio
    async def test_list_invalid_json(
        self,
        mock_orch,
        mock_ctx,
        mock_exec_ctx,
        mock_run_controlled,
    ):
        # Ne doit pas lever d'exception
        result = await handle_post_step(
            "list",
            "not json",
            mock_orch,
            mock_ctx,
            mock_exec_ctx,
            mock_run_controlled,
        )
        
        assert result is None


# ---------------------------------------------------------------------------
# REVIEW STEP
# ---------------------------------------------------------------------------

class TestReviewStep:
    @pytest.mark.asyncio
    async def test_review_delegates(
        self,
        mock_orch,
        mock_ctx,
        mock_exec_ctx,
        mock_run_controlled,
    ):
        with patch(
            "agents.orchestrator.executor.step.post_handler"
            ".handle_review_step"
        ) as mock_handler:
            mock_handler.return_value = None
            
            result = await handle_post_step(
                "review",
                {"approve": True},
                mock_orch,
                mock_ctx,
                mock_exec_ctx,
                mock_run_controlled,
            )
            
            assert mock_handler.called
            assert result is None


# ---------------------------------------------------------------------------
# TEST STEP
# ---------------------------------------------------------------------------

class TestTestStep:
    @pytest.mark.asyncio
    async def test_test_delegates(
        self,
        mock_orch,
        mock_ctx,
        mock_exec_ctx,
        mock_run_controlled,
    ):
        with patch(
            "agents.orchestrator.executor.step.post_handler"
            ".handle_test_step"
        ) as mock_handler:
            mock_handler.return_value = None
            
            result = await handle_post_step(
                "test",
                {"success": True},
                mock_orch,
                mock_ctx,
                mock_exec_ctx,
                mock_run_controlled,
            )
            
            assert mock_handler.called
            assert result is None