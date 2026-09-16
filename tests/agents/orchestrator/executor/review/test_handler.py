# tests/agents/orchestrator/executor/review/test_handler.py

"""Tests pour review/handler.py."""

from __future__ import annotations

import json
from unittest.mock import AsyncMock, MagicMock

import pytest

from agents.orchestrator.executor.review.handler import (
    handle_review_step,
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
def mock_ctx():
    ctx = MagicMock()
    ctx.metadata = {}
    ctx.last_result = None
    ctx.last_step = None
    ctx.workspace_root = "workspace"
    return ctx


@pytest.fixture
def mock_exec_ctx():
    exec_ctx = MagicMock()
    exec_ctx.meta = {"timeline": []}
    exec_ctx.plan = {"steps": [{"type": "edit"}]}
    return exec_ctx


@pytest.fixture
def mock_orch():
    orch = MagicMock()
    orch.agents = {}
    orch.record_failure = MagicMock()
    orch.inject_autonomous_state = MagicMock()
    return orch


# ---------------------------------------------------------------------------
# AUTO APPROVE IF NO EDITS
# ---------------------------------------------------------------------------

class TestAutoApprove:
    @pytest.mark.asyncio
    async def test_no_edits_in_plan(
        self,
        mock_orch,
        mock_ctx,
        mock_exec_ctx,
        mock_run_controlled,
    ):
        # Plan sans edits
        mock_exec_ctx.plan = {"steps": [{"type": "read"}]}
        
        result = await handle_review_step(
            {"approve": False},
            mock_orch,
            mock_ctx,
            mock_exec_ctx,
            mock_run_controlled,
        )
        
        # Auto-approuvé → retourne None
        assert result is None
        assert mock_exec_ctx.meta["review_result"]["approve"] is True


# ---------------------------------------------------------------------------
# APPROVED
# ---------------------------------------------------------------------------

class TestApproved:
    @pytest.mark.asyncio
    async def test_approved_returns_none(
        self,
        mock_orch,
        mock_ctx,
        mock_exec_ctx,
        mock_run_controlled,
    ):
        result = await handle_review_step(
            {"approve": True, "issues": []},
            mock_orch,
            mock_ctx,
            mock_exec_ctx,
            mock_run_controlled,
        )
        
        assert result is None
        assert mock_exec_ctx.meta["review_result"]["approve"] is True


# ---------------------------------------------------------------------------
# REJECTED
# ---------------------------------------------------------------------------

class TestRejected:
    @pytest.mark.asyncio
    async def test_rejected_calls_debugger(
        self,
        mock_orch,
        mock_ctx,
        mock_exec_ctx,
        mock_run_controlled,
    ):
        # Debugger mocké
        debugger = MagicMock()
        debugger.run = AsyncMock(return_value={
            "valid": False,
            "fix_applied": True,
        })
        mock_orch.agents = {"debugger": debugger}
        
        result = await handle_review_step(
            {"approve": False, "issues": ["bad code"]},
            mock_orch,
            mock_ctx,
            mock_exec_ctx,
            mock_run_controlled,
        )
        
        assert result is not None
        assert mock_orch.record_failure.called


# ---------------------------------------------------------------------------
# INVALID RESULT
# ---------------------------------------------------------------------------

class TestInvalidResult:
    @pytest.mark.asyncio
    async def test_invalid_review_result(
        self,
        mock_orch,
        mock_ctx,
        mock_exec_ctx,
        mock_run_controlled,
    ):
        debugger = MagicMock()
        debugger.run = AsyncMock(return_value={"fix_applied": False})
        mock_orch.agents = {"debugger": debugger}
        
        # Résultat non-parsable
        result = await handle_review_step(
            42,
            mock_orch,
            mock_ctx,
            mock_exec_ctx,
            mock_run_controlled,
        )
        
        # Doit être traité comme rejet
        assert result is not None


# ---------------------------------------------------------------------------
# JSON STRING RESULT
# ---------------------------------------------------------------------------

class TestJsonStringResult:
    @pytest.mark.asyncio
    async def test_json_string_approved(
        self,
        mock_orch,
        mock_ctx,
        mock_exec_ctx,
        mock_run_controlled,
    ):
        result = await handle_review_step(
            json.dumps({"approve": True, "issues": []}),
            mock_orch,
            mock_ctx,
            mock_exec_ctx,
            mock_run_controlled,
        )
        
        assert result is None