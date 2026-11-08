# tests/e2e/conftest.py

"""Shared fixtures for E2E scenarios.

The E2E orchestrator is the *real* ``AgentOrchestrator`` wired
with a ``FakeModelManager``. No Ollama required.

Design:
    - The reviewer handler is NOT monkeypatched (unlike
      ``tests/conftest.py``) — we exercise the real review
      step through the pipeline.
    - ``ContextManager.build_context`` is monkeypatched to
      avoid embedding lookups (no vector store in E2E).
"""

from __future__ import annotations

from pathlib import Path
from typing import Any, Callable

import pytest

from forgecode.agents.core.base_agent import AgentContext
from forgecode.agents.orchestrator.base import AgentOrchestrator
from forgecode.agents.orchestrator.config import OrchestratorConfig

from ._fake_llm import DEFAULT_RESPONSES, FakeModelManager



# ---------------------------------------------------------------------------
# WORKSPACE
# ---------------------------------------------------------------------------


@pytest.fixture
def e2e_workspace(tmp_path: Path) -> Path:
    """Isolated workspace with a base ``sample.py`` file."""
    ws = tmp_path / "workspace"
    ws.mkdir()
    (ws / "sample.py").write_text(
        "def foo():\n    return 1\n",
        encoding="utf-8",
    )
    return ws


# ---------------------------------------------------------------------------
# FAKE MODEL MANAGER
# ---------------------------------------------------------------------------


@pytest.fixture
def e2e_fake_manager() -> FakeModelManager:
    """FakeModelManager preloaded with default responses."""
    return FakeModelManager(dict(DEFAULT_RESPONSES))


# ---------------------------------------------------------------------------
# ORCHESTRATOR
# ---------------------------------------------------------------------------


@pytest.fixture
def e2e_orchestrator(
    e2e_workspace: Path,
    e2e_fake_manager: FakeModelManager,
    monkeypatch: pytest.MonkeyPatch,
) -> AgentOrchestrator:
    """Real AgentOrchestrator wired with a FakeModelManager."""
    config = OrchestratorConfig(
        llm=None,
        model_manager=e2e_fake_manager,
        workspace_root=str(e2e_workspace),
    )
    orch = AgentOrchestrator(config=config)

    async def fake_build_context(
        self: Any, query: str
    ) -> list[dict[str, Any]]:
        return [
            {
                "path": str(e2e_workspace / "sample.py"),
                "score": 1.0,
            }
        ]

    monkeypatch.setattr(
        "forgecode.core.context.context_manager"
        ".ContextManager.build_context",
        fake_build_context,
    )

    return orch


# ---------------------------------------------------------------------------
# CONTEXT
# ---------------------------------------------------------------------------


@pytest.fixture
def e2e_ctx(e2e_workspace: Path) -> AgentContext:
    """AgentContext pointing at the E2E workspace."""
    return AgentContext(
        user_input="test",
        history=[],
        workspace_root=str(e2e_workspace),
        metadata={},
    )


# ---------------------------------------------------------------------------
# PROMPT CAPTURE
# ---------------------------------------------------------------------------


@pytest.fixture
def capture_prompts(
    e2e_fake_manager: FakeModelManager,
) -> Callable[[str], list[str]]:
    """Return ``capture_prompts(role) -> list[str]``."""

    def _get(role: str) -> list[str]:
        return e2e_fake_manager.get_by_role(role).prompts

    return _get
