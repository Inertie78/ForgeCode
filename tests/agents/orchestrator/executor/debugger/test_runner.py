# tests/agents/orchestrator/executor/debugger/test_runner.py

"""Tests pour debugger/runner.py."""

from __future__ import annotations

import json
from unittest.mock import AsyncMock, MagicMock

import pytest

from agents.orchestrator.executor.debugger.runner import (
    run_debugger,
)


# ---------------------------------------------------------------------------
# FIXTURES
# ---------------------------------------------------------------------------

@pytest.fixture
def mock_run_controlled():
    """Fonction run_controlled qui exécute directement la coroutine."""
    async def _run(orch, coro):
        return await coro
    return _run


@pytest.fixture
def mock_ctx():
    """Contexte minimal."""
    ctx = MagicMock()
    ctx.metadata = {}
    ctx.last_result = None
    return ctx


@pytest.fixture
def mock_exec_ctx():
    """ExecutionContext minimal."""
    exec_ctx = MagicMock()
    exec_ctx.meta = {
        "timeline": [],
        "debugger_invoked": False,
        "debugger_fix_applied": False,
        "debug_result": None,
    }
    return exec_ctx


# ---------------------------------------------------------------------------
# DEBUGGER UNAVAILABLE
# ---------------------------------------------------------------------------

class TestDebuggerUnavailable:
    @pytest.mark.asyncio
    async def test_orch_none(
        self,
        mock_ctx,
        mock_exec_ctx,
        mock_run_controlled,
    ):
        result, meta = await run_debugger(
            None,
            mock_ctx,
            mock_exec_ctx,
            mock_run_controlled,
        )
        
        data = json.loads(result)
        assert data["valid"] is False
        assert data["debugger_available"] is False
        assert meta["debugger_invoked"] is False
    
    @pytest.mark.asyncio
    async def test_no_debugger_in_agents(
        self,
        mock_ctx,
        mock_exec_ctx,
        mock_run_controlled,
    ):
        orch = MagicMock()
        orch.agents = {}
        
        result, meta = await run_debugger(
            orch,
            mock_ctx,
            mock_exec_ctx,
            mock_run_controlled,
        )
        
        data = json.loads(result)
        assert data["debugger_available"] is False


# ---------------------------------------------------------------------------
# DEBUGGER SUCCESS
# ---------------------------------------------------------------------------

class TestDebuggerSuccess:
    @pytest.mark.asyncio
    async def test_dict_result(
        self,
        mock_ctx,
        mock_exec_ctx,
        mock_run_controlled,
    ):
        debugger = MagicMock()
        debugger.run = AsyncMock(return_value={
            "valid": False,
            "fix_required": True,
            "fix_applied": True,
        })
        
        orch = MagicMock()
        orch.agents = {"debugger": debugger}
        
        result, meta = await run_debugger(
            orch,
            mock_ctx,
            mock_exec_ctx,
            mock_run_controlled,
        )
        
        data = json.loads(result)
        assert data["fix_applied"] is True
        assert data["debugger_available"] is True
        assert meta["debugger_invoked"] is True
        assert meta["debugger_fix_applied"] is True
    
    @pytest.mark.asyncio
    async def test_json_string_result(
        self,
        mock_ctx,
        mock_exec_ctx,
        mock_run_controlled,
    ):
        debugger = MagicMock()
        debugger.run = AsyncMock(return_value=json.dumps({
            "valid": True,
            "fix_applied": False,
        }))
        
        orch = MagicMock()
        orch.agents = {"debugger": debugger}
        
        result, meta = await run_debugger(
            orch,
            mock_ctx,
            mock_exec_ctx,
            mock_run_controlled,
        )
        
        data = json.loads(result)
        assert data["valid"] is True
        assert meta["debugger_fix_applied"] is False


# ---------------------------------------------------------------------------
# DEBUGGER EXCEPTION
# ---------------------------------------------------------------------------

class TestDebuggerException:
    @pytest.mark.asyncio
    async def test_debugger_raises(
        self,
        mock_ctx,
        mock_exec_ctx,
        mock_run_controlled,
    ):
        debugger = MagicMock()
        debugger.run = AsyncMock(side_effect=RuntimeError("boom"))
        
        orch = MagicMock()
        orch.agents = {"debugger": debugger}
        
        result, meta = await run_debugger(
            orch,
            mock_ctx,
            mock_exec_ctx,
            mock_run_controlled,
        )
        
        data = json.loads(result)
        assert data["valid"] is False
        assert data["debugger_available"] is True
        assert "debugger_error" in data
        assert meta["debugger_fix_applied"] is False