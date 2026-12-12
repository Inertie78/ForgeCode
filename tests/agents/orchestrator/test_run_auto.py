# tests/agents/orchestrator/test_run_auto.py

"""Tests de AgentOrchestrator.run_auto."""
from __future__ import annotations

from unittest.mock import AsyncMock, patch

import pytest

from forgecode.agents.orchestrator.base import AgentOrchestrator
from forgecode.core.agent.types import LoopResult
from forgecode.core.planning.evaluators import NullEvaluator


@pytest.fixture
def orchestrator() -> AgentOrchestrator:
    return AgentOrchestrator()


class TestRunAuto:
    @pytest.mark.asyncio
    async def test_uses_null_evaluator(self, orchestrator, tmp_path):
        fake_result = LoopResult(
            objective="test", iterations=1, final_satisfied=True,
        )

        with patch(
            "forgecode.core.agent.autonomous_loop.AutonomousLoop"
        ) as mock_loop:
            mock_loop.return_value.run = AsyncMock(return_value=fake_result)
            result = await orchestrator.run_auto("test", tmp_path)
            assert result is fake_result
            # Vérifie que NullEvaluator est passé (pas None)
            call_kwargs = mock_loop.call_args.kwargs
            assert isinstance(call_kwargs["evaluator"], NullEvaluator)

    @pytest.mark.asyncio
    async def test_empty_objective_raises(self, orchestrator, tmp_path):
        with pytest.raises(ValueError, match="non-empty"):
            await orchestrator.run_auto("", tmp_path)

    @pytest.mark.asyncio
    async def test_non_dir_workspace_raises(self, orchestrator, tmp_path):
        with pytest.raises(ValueError, match="not a directory"):
            await orchestrator.run_auto("x", tmp_path / "nonexistent")
