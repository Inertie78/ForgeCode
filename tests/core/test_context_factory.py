# tests/core/test_context_factory.py

from forgecode.agents.orchestrator.context_factory import ContextFactory
from forgecode.agents.core.base_agent import AgentContext


def test_context_factory():
    cf = ContextFactory(workspace_root="workspace")
    ctx = cf.create("hello", history=["old"])

    assert isinstance(ctx, AgentContext)
    assert ctx.user_input == "hello"
    assert ctx.history == ["old"]
    assert ctx.workspace_root == "workspace"
