# tests/benchmarks/orchestrator/conftest.py

"""Fixtures pour les tests de l'orchestrateur."""

from __future__ import annotations

from pathlib import Path

import pytest

from forgecode.agents.orchestrator.base import AgentOrchestrator
from forgecode.agents.orchestrator.config import OrchestratorConfig

from .fake_llm import FakeModelManager, OrchFakeLLM
from .responses import DEFAULT_RESPONSES


@pytest.fixture
def workspace(tmp_path: Path) -> Path:
    """Workspace vide pour les tests."""
    ws = tmp_path / "workspace"
    ws.mkdir()
    return ws


@pytest.fixture
def fake_manager() -> FakeModelManager:
    """FakeModelManager avec réponses par défaut."""
    return FakeModelManager(DEFAULT_RESPONSES)


@pytest.fixture
def fake_orch(
    workspace: Path,
    fake_manager: FakeModelManager,
) -> AgentOrchestrator:
    """
    AgentOrchestrator réel configuré avec un FakeModelManager.

    Aucun Ollama n'est requis : tous les LLMs sont factices.
    """
    config = OrchestratorConfig(
        llm=None,
        model_manager=fake_manager,
        workspace_root=str(workspace),
    )
    return AgentOrchestrator(config=config)
