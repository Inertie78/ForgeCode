# tests/agents/orchestrator/executor/test/test_step_handler.py

"""Tests pour test/handler.py."""

from __future__ import annotations

from unittest.mock import AsyncMock, MagicMock

import pytest

from forgecode.agents.orchestrator.executor.test.handler import (
    handle_test_step,
)


# ... fixtures identiques ...


class TestTestsPassed:
    @pytest.mark.asyncio
    async def test_pass_returns_none(
        self, mock_orch, mock_ctx, mock_exec_ctx, mock_run_controlled,
        make_tool_result,
    ):
        result = await handle_test_step(
            make_tool_result(
                success=True,
                metadata={"status": "PASS"},
            ),
            mock_orch,
            mock_ctx,
            mock_exec_ctx,
            mock_run_controlled,
        )

        assert result is None
        assert mock_exec_ctx.meta["test_failed"] is False

class TestTestsFailed:

    @pytest.mark.asyncio
    async def test_no_tests_calls_debugger(
        self, mock_orch, mock_ctx, mock_exec_ctx, mock_run_controlled,
        make_tool_result,
    ):
        """Bug B : NO_TESTS est un échec de vérification."""
        debugger = MagicMock()
        debugger.run = AsyncMock(return_value={
            "valid": False,
            "fix_applied": False,
        })
        mock_orch.agents = {"debugger": debugger}

        result = await handle_test_step(
            make_tool_result(
                success=False,
                metadata={"status": "NO_TESTS"},
            ),
            mock_orch,
            mock_ctx,
            mock_exec_ctx,
            mock_run_controlled,
        )

        assert result is not None
        assert mock_exec_ctx.meta["test_failed"] is True

    @pytest.mark.asyncio
    async def test_fail_calls_debugger(
        self, mock_orch, mock_ctx, mock_exec_ctx, mock_run_controlled,
        make_tool_result,
    ):
        debugger = MagicMock()
        debugger.run = AsyncMock(return_value={
            "valid": False,
            "fix_applied": False,
        })
        mock_orch.agents = {"debugger": debugger}

        result = await handle_test_step(
            make_tool_result(
                success=False,
                metadata={"status": "FAIL"},
            ),
            mock_orch,
            mock_ctx,
            mock_exec_ctx,
            mock_run_controlled,
        )

        assert result is not None
        assert mock_exec_ctx.meta["test_failed"] is True
