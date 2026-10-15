# tests/agents/orchestrator/test_execution_context.py

from forgecode.agents.orchestrator.execution_context import ExecutionContext
from forgecode.agents.orchestrator.backup_manager import FileBackupManager


class DummyOrch:
    tools = {"x": 1}


def test_execution_context_init():
    orch = DummyOrch()
    ctx = ExecutionContext(orch)

    assert isinstance(ctx.backup, FileBackupManager)
    assert ctx.tools == {"x": 1}
    assert "timeline" in ctx.meta
