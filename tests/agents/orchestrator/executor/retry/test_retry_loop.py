# tests/agents/orchestrator/executor/retry/test_retry_loop.py

"""Tests pour retry/retry_loop.py."""

from __future__ import annotations

from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from agents.orchestrator.executor.retry.retry_loop import (
    run_plan_with_retry,
    _resolve_max_retries,
    _handle_max_retries,
    _prepare_next_attempt,
)


# ---------------------------------------------------------------------------
# RESOLVE MAX RETRIES
# ---------------------------------------------------------------------------

class TestResolveMaxRetries:
    def test_default(self):
        exec_ctx = MagicMock()
        exec_ctx.meta = {}
        
        assert _resolve_max_retries(exec_ctx) == 1
    
    def test_custom_value(self):
        exec_ctx = MagicMock()
        exec_ctx.meta = {"max_retries": 5}
        
        assert _resolve_max_retries(exec_ctx) == 5
    
    def test_negative_clamped_to_zero(self):
        exec_ctx = MagicMock()
        exec_ctx.meta = {"max_retries": -3}
        
        assert _resolve_max_retries(exec_ctx) == 0
    
    def test_invalid_value(self):
        exec_ctx = MagicMock()
        exec_ctx.meta = {"max_retries": "invalid"}
        
        result = _resolve_max_retries(exec_ctx)
        assert result == 1
        assert exec_ctx.meta["max_retries"] == 1


# ---------------------------------------------------------------------------
# HANDLE MAX RETRIES
# ---------------------------------------------------------------------------

class TestHandleMaxRetries:
    def test_returns_failure(self):
        exec_ctx = MagicMock()
        exec_ctx.meta = {
            "max_retries": 1,
            "debug_result": {"error": "test"},
        }
        
        with patch(
            "agents.orchestrator.executor.retry.helpers.log_complete"
        ):
            result, meta = _handle_max_retries(
                {"last": "result"},
                exec_ctx,
            )
        
        assert result["success"] is False
        assert result["execution_stopped"] is True
        assert result["last_result"] == {"last": "result"}


# ---------------------------------------------------------------------------
# PREPARE NEXT ATTEMPT
# ---------------------------------------------------------------------------

class TestPrepareNextAttempt:
    def test_adds_timeline(self):
        exec_ctx = MagicMock()
        exec_ctx.meta = {"timeline": []}
        
        _prepare_next_attempt(1, 3, exec_ctx)
        
        assert len(exec_ctx.meta["timeline"]) == 1
        assert "[Retry]" in exec_ctx.meta["timeline"][0]
        assert "attempt 2" in exec_ctx.meta["timeline"][0]


# ---------------------------------------------------------------------------
# RUN PLAN WITH RETRY - EMPTY
# ---------------------------------------------------------------------------

class TestRunPlanEmpty:
    @pytest.mark.asyncio
    async def test_empty_steps(self):
        orch = MagicMock()
        dispatcher = MagicMock()
        ctx = MagicMock()
        exec_ctx = MagicMock()
        exec_ctx.meta = {
            "timeline": [],
            "max_retries": 1,
            "retry_count": 0,
        }
        
        with patch(
            "agents.orchestrator.executor.retry.retry_loop"
            "._execute_single_step"
        ) as mock_step:
            mock_step.return_value = MagicMock(
                is_terminal=False,
                retry_requested=False,
                result={"success": True},
                meta=exec_ctx.meta,
            )
            
            result, meta = await run_plan_with_retry(
                orch,
                dispatcher,
                ctx,
                exec_ctx,
                [],
                {},
            )
        
        assert isinstance(meta, dict)


# ---------------------------------------------------------------------------
# RUN PLAN WITH RETRY - TERMINAL
# ---------------------------------------------------------------------------

class TestRunPlanTerminal:
    @pytest.mark.asyncio
    async def test_terminal_step_stops_immediately(self):
        orch = MagicMock()
        dispatcher = MagicMock()
        ctx = MagicMock()
        exec_ctx = MagicMock()
        exec_ctx.meta = {
            "timeline": [],
            "max_retries": 1,
            "retry_count": 0,
        }
        
        terminal_result = {"success": False, "execution_stopped": True}
        
        with patch(
            "agents.orchestrator.executor.retry.retry_loop"
            "._execute_single_step"
        ) as mock_step:
            mock_step.return_value = MagicMock(
                is_terminal=True,
                retry_requested=False,
                result=terminal_result,
                meta=exec_ctx.meta,
            )
            
            result, meta = await run_plan_with_retry(
                orch,
                dispatcher,
                ctx,
                exec_ctx,
                [{"type": "edit"}],
                {},
            )
        
        assert result == terminal_result