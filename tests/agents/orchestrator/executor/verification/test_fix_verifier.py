# tests/agents/orchestrator/executor/verification/test_fix_verifier.py

"""Tests pour verification/fix_verifier.py."""

from __future__ import annotations

from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from agents.orchestrator.executor.verification.fix_verifier import (
    verify_fix_by_test,
)


# ---------------------------------------------------------------------------
# FIXTURES
# ---------------------------------------------------------------------------

@pytest.fixture
def mock_orch():
    return MagicMock()


@pytest.fixture
def mock_dispatcher():
    dispatcher = MagicMock()
    dispatcher.dispatch = AsyncMock()
    return dispatcher


@pytest.fixture
def mock_ctx():
    ctx = MagicMock()
    ctx.metadata = {}
    ctx.workspace_root = "workspace"
    return ctx


@pytest.fixture
def mock_exec_ctx():
    exec_ctx = MagicMock()
    exec_ctx.meta = {"timeline": []}
    return exec_ctx


# ---------------------------------------------------------------------------
# NO TEST STEP
# ---------------------------------------------------------------------------

class TestNoTestStep:
    @pytest.mark.asyncio
    async def test_no_test_step_returns_false(
        self,
        mock_orch,
        mock_dispatcher,
        mock_ctx,
        mock_exec_ctx,
    ):
        steps = [
            {"type": "read"},
            {"type": "edit"},
        ]
        
        result = await verify_fix_by_test(
            mock_orch,
            mock_dispatcher,
            mock_ctx,
            mock_exec_ctx,
            steps,
        )
        
        assert result is False
    
    @pytest.mark.asyncio
    async def test_empty_steps(
        self,
        mock_orch,
        mock_dispatcher,
        mock_ctx,
        mock_exec_ctx,
    ):
        result = await verify_fix_by_test(
            mock_orch,
            mock_dispatcher,
            mock_ctx,
            mock_exec_ctx,
            [],
        )
        
        assert result is False


# ---------------------------------------------------------------------------
# TESTS PASS
# ---------------------------------------------------------------------------

class TestTestsPass:
    @pytest.mark.asyncio
    async def test_tests_pass_returns_true(
        self,
        mock_orch,
        mock_dispatcher,
        mock_ctx,
        mock_exec_ctx,
    ):
        # ✅ NOUVEAU NOM : fix_verifier
        with patch(
            "agents.orchestrator.executor.verification"
            ".fix_verifier.execute_step"
        ) as mock_exec:
            mock_exec.return_value = {
                "success": True,
                "status": "PASS",
            }
            
            steps = [{"type": "test"}]
            
            result = await verify_fix_by_test(
                mock_orch,
                mock_dispatcher,
                mock_ctx,
                mock_exec_ctx,
                steps,
            )
            
            assert result is True


# ---------------------------------------------------------------------------
# TESTS FAIL
# ---------------------------------------------------------------------------

class TestTestsFail:
    @pytest.mark.asyncio
    async def test_tests_fail_returns_false(
        self,
        mock_orch,
        mock_dispatcher,
        mock_ctx,
        mock_exec_ctx,
    ):
        # ✅ NOUVEAU NOM : fix_verifier
        with patch(
            "agents.orchestrator.executor.verification"
            ".fix_verifier.execute_step"
        ) as mock_exec:
            mock_exec.return_value = {
                "success": False,
                "status": "FAIL",
            }
            
            steps = [{"type": "test"}]
            
            result = await verify_fix_by_test(
                mock_orch,
                mock_dispatcher,
                mock_ctx,
                mock_exec_ctx,
                steps,
            )
            
            assert result is False


# ---------------------------------------------------------------------------
# EXCEPTION
# ---------------------------------------------------------------------------

class TestException:
    @pytest.mark.asyncio
    async def test_exception_returns_false(
        self,
        mock_orch,
        mock_dispatcher,
        mock_ctx,
        mock_exec_ctx,
    ):
        # ✅ NOUVEAU NOM : fix_verifier
        with patch(
            "agents.orchestrator.executor.verification"
            ".fix_verifier.execute_step"
        ) as mock_exec:
            mock_exec.side_effect = RuntimeError("boom")
            
            steps = [{"type": "test"}]
            
            result = await verify_fix_by_test(
                mock_orch,
                mock_dispatcher,
                mock_ctx,
                mock_exec_ctx,
                steps,
            )
            
            assert result is False