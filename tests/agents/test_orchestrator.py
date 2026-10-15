# tests/agents/test_orchestrator.py

import pytest
from forgecode.agents.orchestrator.base import AgentOrchestrator
from forgecode.agents.core.base_agent import AgentContext

class DummyAgent:
    async def run(self, ctx):
        return "ok"

@pytest.mark.asyncio
async def test_orchestrator_routing(monkeypatch):

    # Patch handle_planner_flow pour bypass la vraie logique
    async def fake_flow(self, ctx):
        return "ok", {"timeline": []}

    monkeypatch.setattr("forgecode.agents.orchestrator.base.handle_planner_flow", fake_flow)

    orch = AgentOrchestrator(
        planner=DummyAgent(),
        coding=DummyAgent(),
        debugger=DummyAgent(),
        reviewer=DummyAgent(),
        architect=DummyAgent(),
        context_manager=None
    )

    ctx = AgentContext("fix bug", [], ".", {})
    result = await orch.handle(ctx)
    assert result == "ok"
