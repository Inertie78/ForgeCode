# tests/agents/orchestrator/executor/conftest.py

"""
Fixtures partagées pour les tests de l'executor.
"""

from __future__ import annotations

from pathlib import Path
from unittest.mock import AsyncMock, MagicMock

import pytest

from forgecode.tools.base_tool import ToolResult   # 👈 IMPORT DU VRAI ToolResult


# ---------------------------------------------------------------------------
# FACTORY : créer un VRAI ToolResult
# ---------------------------------------------------------------------------

@pytest.fixture
def make_tool_result():
    """
    Factory pour créer des ToolResult RÉELS.

    Utilisation :
        result = make_tool_result(success=True, metadata={"status": "PASS"})
    """
    def _make(
        success: bool = True,
        output: object = None,
        error: str | None = None,
        metadata: dict | None = None,
    ) -> ToolResult:
        return ToolResult(
            success=success,
            output=output,
            error=error,
            metadata=metadata or {},
        )
    return _make


# ---------------------------------------------------------------------------
# MOCK CONTEXT
# ---------------------------------------------------------------------------

@pytest.fixture
def mock_ctx(tmp_path: Path) -> MagicMock:
    """Contexte avec workspace_root pointant vers tmp_path."""
    ctx = MagicMock()
    ctx.workspace_root = str(tmp_path)
    ctx.metadata = {}
    ctx.last_result = None
    ctx.last_step = None
    return ctx


@pytest.fixture
def mock_exec_ctx() -> MagicMock:
    """ExecutionContext mocké."""
    exec_ctx = MagicMock()
    exec_ctx.meta = {
        "timeline": [],
        "errors_detected": 0,
        "retry_count": 0,
        "max_retries": 1,
    }
    exec_ctx.plan = None
    return exec_ctx


@pytest.fixture
def mock_orch() -> MagicMock:
    """Orchestrateur mocké."""
    orch = MagicMock()
    orch.agents = {}
    orch.tools = {}
    orch.run_controlled = AsyncMock(side_effect=lambda coro: coro)
    return orch


@pytest.fixture
def mock_dispatcher() -> MagicMock:
    """StepDispatcher mocké."""
    dispatcher = MagicMock()
    dispatcher.dispatch = AsyncMock(return_value={"success": True})
    return dispatcher


# ---------------------------------------------------------------------------
# HELPER : créer un workspace avec des fichiers
# ---------------------------------------------------------------------------

@pytest.fixture
def workspace_with_files(tmp_path: Path) -> Path:
    """Crée un workspace avec 2 fichiers Python."""
    (tmp_path / "main.py").write_text("print('hello')")
    (tmp_path / "forgecode.utils.py").write_text("def foo(): pass")
    return tmp_path


# ---------------------------------------------------------------------------
# MOCK RUN CONTROLLED
# ---------------------------------------------------------------------------

@pytest.fixture
def mock_run_controlled():
    """
    Fonction run_controlled qui exécute directement la coroutine.

    Utilisée par les handlers review, test, debugger.
    """
    async def _run(orch, coro):
        return await coro
    return _run
