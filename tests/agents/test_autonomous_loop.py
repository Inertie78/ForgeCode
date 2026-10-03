# tests/agents/test_autonomous_loop.py

import pytest
from forgecode.agents.autonomous.iteration_loop import AutonomousLoop
from forgecode.agents.core.base_agent import AgentContext


class DummyOrch:
    def __init__(self):
        self._failure_history = []
        self._retry_count = 0
        self._is_retry = False

    async def handle_with_meta(self, ctx):
        return "ok", {"timeline": []}

    def inject_autonomous_state(self, ctx):
        if ctx.data is None:
            ctx.data = {}
        ctx.data["failure_history"] = self._failure_history
        ctx.data["is_retry"] = self._is_retry
        ctx.data["retry_count"] = self._retry_count

    def record_success(self):
        self._failure_history = []
        self._is_retry = False
        self._retry_count = 0


@pytest.mark.asyncio
async def test_autonomous_loop_success():
    orch = DummyOrch()
    loop = AutonomousLoop(orch, template_engine=type("T", (), {"render": lambda *a, **k: "msg"}))
    ctx = AgentContext("x", [], ".", {})

    success, msg, diff, tools, last = await loop.run_iterations(ctx, [])
    assert success


@pytest.mark.asyncio
async def test_autonomous_loop_success_message():
    orch = DummyOrch()
    loop = AutonomousLoop(orch, template_engine=type("T", (), {"render": lambda *a, **k: "msg"}))
    ctx = AgentContext("x", [], ".", {})

    success, msg, diff, tools, last = await loop.run_iterations(ctx, [])
    assert success
    assert msg == "msg"
