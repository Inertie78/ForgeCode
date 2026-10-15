# tests/agents/test_react_step_executor.py

import pytest
from forgecode.agents.react.step_executor import ReactStepExecutor


class DummyTool:
    async def run(self, **k):
        return {"ok": True}


class DummyAgent:
    name = "A"

    logger = type(
        "L",
        (),
        {
            "info": lambda *a, **k: None,
            "warning": lambda *a, **k: None,
            "error": lambda *a, **k: None,
            "debug": lambda *a, **k: None,
        },
    )

    async def llm_complete(self, sys, msg):
        return "Thought: ok\nAction: finish\nActionInput: {\"output\": \"done\"}"

    async def remember(self, *a, **k):
        pass

    def get_tool(self, name):
        return None


@pytest.mark.asyncio
async def test_step_executor_finish():
    ex = ReactStepExecutor()
    agent = DummyAgent()
    tpl = lambda *a, **k: "msg"

    result, finished = await ex.execute(agent, None, 1, "t", "finish", {"output": "done"}, tpl)
    assert finished
    assert result == "done"
