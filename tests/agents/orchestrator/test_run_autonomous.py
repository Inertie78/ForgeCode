# tests/agents/orchestrator/test_run_autonomous.py

"""Tests D34.3 : point d'entrée ``AgentOrchestrator.run_autonomous``."""

from __future__ import annotations

from pathlib import Path
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from forgecode.agents.core.base_agent import AgentContext
from forgecode.agents.orchestrator.base import AgentOrchestrator


@pytest.fixture
def fake_orch(tmp_path: Path) -> AgentOrchestrator:
    """AgentOrchestrator avec components fake (pas de LLM réel)."""
    config = MagicMock()
    config.llm = MagicMock()
    config.workspace_root = str(tmp_path)
    config.enable_procedural_memory = True

    orch = AgentOrchestrator.__new__(AgentOrchestrator)
    orch.config = config
    orch.components = MagicMock()
    orch.components.procedural_memory = MagicMock()
    orch.state = MagicMock()
    return orch


def test_build_autonomous_context_returns_agent_context(fake_orch) -> None:
    """D34.3-01 : retourne un AgentContext avec les 4 champs requis."""
    ctx = fake_orch.build_autonomous_context("test objective")
    assert isinstance(ctx, AgentContext)
    assert ctx.user_input == "test objective"
    assert ctx.history == []
    assert ctx.workspace_root == fake_orch.config.workspace_root
    assert ctx.metadata == {}


async def test_run_autonomous_delegates_to_loop(
    fake_orch, tmp_path: Path
) -> None:
    """D34.3-02 : instancie et exécute AutonomousLoop."""
    fake_result = MagicMock(final_satisfied=True, iterations=1)

    with patch(
        "forgecode.core.agent.autonomous_loop.AutonomousLoop"
    ) as loop_cls:
        loop_cls.return_value.run = AsyncMock(return_value=fake_result)
        result = await fake_orch.run_autonomous("obj", tmp_path)

    assert result.final_satisfied is True
    loop_cls.return_value.run.assert_awaited_once_with("obj", tmp_path)


async def test_run_autonomous_uses_procedural_memory(
    fake_orch, tmp_path: Path
) -> None:
    """D34.3-02 : le planner reçoit ``components.procedural_memory``."""
    with patch(
        "forgecode.core.planning.autonomous_planner.AutonomousPlanner"
    ) as planner_cls, patch(
        "forgecode.core.agent.autonomous_loop.AutonomousLoop"
    ) as loop_cls:
        loop_cls.return_value.run = AsyncMock(return_value=MagicMock())
        await fake_orch.run_autonomous("obj", tmp_path)

    _, kwargs = planner_cls.call_args
    assert kwargs["memory"] is fake_orch.components.procedural_memory
    assert kwargs["recall_k"] == 3


async def test_run_autonomous_rejects_empty_objective(
    fake_orch, tmp_path: Path
) -> None:
    """D34.3-02 : objective vide → ValueError."""
    with pytest.raises(ValueError, match="objective"):
        await fake_orch.run_autonomous("", tmp_path)


async def test_run_autonomous_rejects_non_dir_workspace(
    fake_orch,
) -> None:
    """D34.3-02 : workspace non-dir → ValueError."""
    with pytest.raises(ValueError, match="workspace"):
        await fake_orch.run_autonomous("obj", Path("/nonexistent"))


async def test_run_autonomous_passes_custom_budget(
    fake_orch, tmp_path: Path
) -> None:
    """D34.3-02 : budget custom propagé."""
    from forgecode.core.agent.autonomous_loop import Budget

    custom_budget = Budget(max_iterations=5, max_seconds=120, max_tokens=50_000)

    with patch(
        "forgecode.core.agent.autonomous_loop.AutonomousLoop"
    ) as loop_cls:
        loop_cls.return_value.run = AsyncMock(return_value=MagicMock())
        await fake_orch.run_autonomous("obj", tmp_path, budget=custom_budget)

    _, kwargs = loop_cls.call_args
    assert kwargs["budget"] is custom_budget
