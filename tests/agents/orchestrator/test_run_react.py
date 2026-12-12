# tests/agents/orchestrator/test_run_react.py

"""Tests de AgentOrchestrator.run_react."""
from __future__ import annotations

from unittest.mock import AsyncMock, patch

import pytest

from forgecode.agents.orchestrator.base import AgentOrchestrator
from forgecode.core.agent.types import Budget, LoopResult
from forgecode.core.events.payloads import LoopCompleted, LoopStarted


@pytest.fixture
def orchestrator() -> AgentOrchestrator:
    return AgentOrchestrator()


class TestRunReact:
    @pytest.mark.asyncio
    async def test_empty_objective_raises(self, orchestrator, tmp_path):
        with pytest.raises(ValueError, match="non-empty"):
            await orchestrator.run_react("", tmp_path)

    @pytest.mark.asyncio
    async def test_non_dir_workspace_raises(self, orchestrator, tmp_path):
        with pytest.raises(ValueError, match="not a directory"):
            await orchestrator.run_react("x", tmp_path / "nonexistent")

    @pytest.mark.asyncio
    async def test_emits_events_on_bus(self, orchestrator, tmp_path):
        async def fake_events(ctx):
            yield LoopStarted(objective="test", budget=Budget())
            yield LoopCompleted(
                result=LoopResult(
                    objective="test",
                    iterations=1,
                    final_satisfied=True,
                )
            )

        with patch.object(
            orchestrator, "react_loop_events", fake_events
        ), patch.object(
            orchestrator.event_bus, "emit_loop", new=AsyncMock()
        ) as mock_emit:
            await orchestrator.run_react("test", tmp_path)
            assert mock_emit.await_count >= 2

    @pytest.mark.asyncio
    async def test_returns_loop_result(self, orchestrator, tmp_path):
        async def fake_events(ctx):
            yield LoopCompleted(
                result=LoopResult(
                    objective="test",
                    iterations=3,
                    final_satisfied=True,
                )
            )

        with patch.object(orchestrator, "react_loop_events", fake_events), \
             patch.object(orchestrator.event_bus, "emit_loop", new=AsyncMock()):
            result = await orchestrator.run_react("test", tmp_path)
            assert result.final_satisfied is True
            assert result.iterations == 3
