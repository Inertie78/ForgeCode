# tests/agents/test_react_loop_finish.py

import pytest
from forgecode.agents.react.react_loop import ReActLoop
from forgecode.agents.core.base_agent import AgentContext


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
        return "Thought: ok\nAction: finish\nActionInput: {}"


    async def remember(self, *a, **k):
        pass

    def get_tool(self, name):
        return None

    def get_system_prompt(self):
        return ""  # nouveau


@pytest.mark.asyncio
async def test_react_loop_finish(monkeypatch):
    # Nouveau mock : on remplace TemplateEngine._load_file
    def fake_load_file(filename):
        return (
            "[REACT_SYSTEM_PROMPT]\nX\n"
            "[REACT_STEP_START]\nY\n"
            "[REACT_THOUGHT_LOG]\nZ\n"
            "[REACT_FINISH_LOG]\nF\n"
            "[REACT_MAX_STEPS]\nM"
        )

    monkeypatch.setattr(
        "forgecode.utils.templates.engine.TemplateEngine._load_file",
        lambda self, filename: fake_load_file(filename)
    )

    loop = ReActLoop(max_steps=1)
    agent = DummyAgent()
    ctx = AgentContext("x", [], ".", {})

    out = await loop.run(agent, ctx, "dummy", lambda t, s, c: "prompt")

    assert out == "ok"
