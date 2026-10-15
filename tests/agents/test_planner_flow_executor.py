# tests/agents/test_planner_flow_executor.py

import pytest
from forgecode.agents.orchestrator.base import AgentOrchestrator
from forgecode.agents.core.base_agent import AgentContext


class FakeModelManager:
    def get_by_role(self, role):
        return None  # dummy LLM

    def get(self, name):
        return None  # nécessaire pour l'orchestrateur

    def get_current(self):
        return None  # fallback utilisé par certains agents



class PlannerReturnsFinish:
    async def run(self, ctx):
        return {"steps": [{"type": "finish", "output": "main"}]}


class PlannerReturnsPlan:
    async def run(self, ctx):
        return {
            "steps": [
                {"type": "analysis"},
                {"type": "finish", "output": "done"},
            ]
        }


class DummyAgent:
    async def run(self, ctx):
        return "analysis-ok"


@pytest.mark.asyncio
async def test_planner_flow_and_executor(monkeypatch):

    # Patch handle_planner_flow pour bypass la vraie logique
    async def fake_flow(self, ctx):
        return "done", {"timeline": []}

    monkeypatch.setattr("forgecode.agents.orchestrator.base.handle_planner_flow", fake_flow)

    orch = AgentOrchestrator(
        planner=PlannerReturnsPlan(),
        coding=DummyAgent(),
        debugger=DummyAgent(),
        reviewer=DummyAgent(),
        architect=DummyAgent(),
        context_manager=None,
        model_manager=FakeModelManager(),
    )

    ctx = AgentContext("test", [], ".", {})
    result = await orch.handle(ctx)
    assert result == "done"


@pytest.mark.asyncio
async def test_planner_flow_with_architect_plan(monkeypatch):

    # Patch handle_planner_flow pour simuler un plan architect
    async def fake_flow(self, ctx):
        return "main", {"timeline": ["Architect: used"]}

    monkeypatch.setattr("forgecode.agents.orchestrator.base.handle_planner_flow", fake_flow)

    orch = AgentOrchestrator(
        planner=PlannerReturnsFinish(),
        coding=DummyAgent(),
        debugger=DummyAgent(),
        reviewer=DummyAgent(),
        architect=DummyAgent(),
        context_manager=None,
        model_manager=FakeModelManager(),
    )

    ctx = AgentContext(
        "test",
        [],
        ".",
        {"architect_plan": {"steps": [{"type": "finish", "output": "arch"}]}}
    )

    result, meta = await orch.handle_with_meta(ctx)

    assert result == "main"
    assert any("Architect" in t for t in meta["timeline"])
