# tests/agents/test_agent_orchestrator.py

import pytest
from forgecode.agents.orchestrator.base import AgentOrchestrator


@pytest.mark.asyncio
async def test_agent_orchestrator_handle(monkeypatch):
    # Fake startup validation
    monkeypatch.setattr(
        "forgecode.agents.orchestrator.base.StartupValidator.validate",
        lambda self: None
    )

    # Fake planner flow
    async def fake_flow(self, ctx):
        return "done", {"timeline": []}

    monkeypatch.setattr("forgecode.agents.orchestrator.base.handle_planner_flow", fake_flow)

    orch = AgentOrchestrator(
        llm=None,
        tools={},
        memory=None,
        workspace_root="workspace",
    )

    result = await orch.handle("hello")
    assert result == "done"
