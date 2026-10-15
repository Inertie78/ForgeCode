# tests/agents/test_agents.py

import pytest
from forgecode.agents.specialized.coding_agent import CodingAgent
from forgecode.agents.core.base_agent import AgentContext

class DummyLLM:
    def build_request(self, **k):
        return k

    async def complete(self, req):
        return type(
            "R",
            (),
            {"text": "Thought: done\nAction: finish\nActionInput: {}"}
        )

class DummyTool:
    name = "noop"
    description = "noop"
    async def run(self, **k): return None

class DummyContextManager:
    async def build_context(self, x): return []

@pytest.mark.asyncio
async def test_coding_agent_runs():
    agent = CodingAgent(
        llm=DummyLLM(),
        tools={"noop": DummyTool()},
        memory=None,
        context_manager=DummyContextManager()
    )
    ctx = AgentContext("test", [], ".", {})
    result = await agent.run(ctx)

    # Le CodingAgent peut renvoyer une string ou un dict → on normalise
    if isinstance(result, dict) and "result" in result:
        result = result["result"]

    assert result == "done"
