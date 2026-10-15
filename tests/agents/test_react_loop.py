# tests/agents/test_react_loop.py

import pytest
from forgecode.agents.react.react_loop import ReActLoop
from forgecode.agents.core.base_agent import AgentContext

class DummyTool:
    name = "echo"
    description = "returns input"
    async def run(self, **kwargs):
        return kwargs

class DummyAgent:
    name = "Dummy"
    tools = {"echo": DummyTool()}

    logger = type("L", (), {
        "info": lambda *a, **k: None,
        "warning": lambda *a, **k: None,
        "error": lambda *a, **k: None,
        "debug": lambda *a, **k: None,
    })

    async def llm_complete(self, system_prompt, messages):
        return (
            "Thought: ok\n"
            "Action: finish\n"
            "ActionInput: {}"
        )


    async def remember(self, *a, **k):
        pass

    def get_tool(self, name):
        return self.tools[name]

    def get_system_prompt(self):
        return ""  # nouveau, pour coller à ReActLoop


@pytest.mark.asyncio
async def test_react_loop_basic():
    loop = ReActLoop(max_steps=1)
    agent = DummyAgent()
    ctx = AgentContext("test", [], ".", {})

    result = await loop.run(agent, ctx, "dummy", lambda t, s, c: "prompt")
    assert result == "ok"
