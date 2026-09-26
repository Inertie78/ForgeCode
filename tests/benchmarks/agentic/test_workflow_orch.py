"""Tests de benchmarks.agentic.workflow_orch."""

from __future__ import annotations

from pathlib import Path

import pytest

from benchmarks.agentic.workflow_orch import build_orchestrator


class TestBuildOrchestrator:
    def test_uses_llm_instance_not_name(self):
        """Le LLM passé doit être une instance, pas un str."""
        orch = build_orchestrator()
        assert orch.config.llm is not None
        assert not isinstance(orch.config.llm, str)
        assert hasattr(orch.config.llm, "build_request")

    def test_raises_if_no_current_model(self, monkeypatch):
        """build_orchestrator doit échouer clairement si pas de modèle courant."""
        class FakeManager:
            def get_current(self):
                return None
            def get(self, name):
                raise AssertionError("get() ne doit pas être appelé si get_current() est None")

        monkeypatch.setattr(
            "benchmarks.agentic.workflow_orch.load_models_from_config",
            lambda path: FakeManager(),
        )
        with pytest.raises(RuntimeError, match="No current model configured"):
            build_orchestrator()

    def test_raises_if_model_not_loadable(self, monkeypatch):
        """build_orchestrator doit échouer si le modèle n'est pas chargeable."""
        class FakeManager:
            def get_current(self):
                return "missing-model"
            def get(self, name):
                return None

        monkeypatch.setattr(
            "benchmarks.agentic.workflow_orch.load_models_from_config",
            lambda path: FakeManager(),
        )
        with pytest.raises(RuntimeError, match="could not be loaded"):
            build_orchestrator()
