# tests/benchmarks/orchestrator/test_orch_smoke.py

"""
Tests smoke de l'orchestrateur avec LLM factice (dette #9).

Vérifie que :
- l'orchestrateur s'instancie sans Ollama
- les agents utilisent des LazyLLM pointant sur le FakeModelManager
- le planner flow démarre et s'exécute
"""

from __future__ import annotations

import pytest

from forgecode.agents.orchestrator.base import AgentOrchestrator
from forgecode.models.core.lazy_llm import LazyLLM


class TestOrchestratorSmoke:
    def test_orchestrator_starts_without_ollama(
        self, fake_orch: AgentOrchestrator
    ):
        """L'orchestrateur doit s'instancier sans accès Ollama."""
        assert fake_orch is not None
        assert fake_orch.config.model_manager is not None
        assert fake_orch.config.llm is None  # lazy loading

    def test_agents_use_lazy_llm(
        self, fake_orch: AgentOrchestrator
    ):
        """Chaque agent doit avoir un LazyLLM (proxy)."""
        assert "planner" in fake_orch.components.agents
        planner = fake_orch.components.agents["planner"]
        assert isinstance(planner.llm, LazyLLM)

    def test_lazy_llm_points_to_fake_manager(
        self, fake_orch: AgentOrchestrator
    ):
        """Le LazyLLM doit pointer sur le FakeModelManager."""
        planner = fake_orch.components.agents["planner"]
        lazy = planner.llm
        assert lazy._manager is fake_orch.config.model_manager

    @pytest.mark.asyncio
    async def test_handle_with_meta_runs(
        self, fake_orch: AgentOrchestrator
    ):
        """Un appel à handle_with_meta doit s'exécuter sans erreur."""
        ctx = fake_orch.context_factory.create(
            "Écris une fonction hello dans solution.py"
        )
        # On ne vérifie pas le résultat, juste l'absence de crash
        try:
            await fake_orch.handle_with_meta(ctx)
        except Exception as exc:  # noqa: BLE001
            pytest.fail(f"handle_with_meta a levé : {exc}")
