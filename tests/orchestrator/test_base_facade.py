# tests/agents/orchestrator/test_base_facade.py

from __future__ import annotations

from unittest.mock import MagicMock, patch

import pytest

from agents.orchestrator.base import AgentOrchestrator
from agents.orchestrator.config import OrchestratorConfig


@pytest.fixture(autouse=True)
def disable_startup_validator(monkeypatch):
    """Ne pas valider le startup dans les tests."""
    monkeypatch.setattr(
        "agents.orchestrator.base.StartupValidator.validate",
        lambda self: None,
    )


@pytest.fixture
def minimal_orch():
    """Orchestrator minimal pour tests de façade."""
    return AgentOrchestrator(
        llm=None,
        tools={},
        memory=MagicMock(),
        context_manager=MagicMock(),
    )


# ---------------------------------------------------------------------------
# INIT (les 2 formes)
# ---------------------------------------------------------------------------


def test_init_with_kwargs(minimal_orch):
    assert minimal_orch is not None
    assert minimal_orch.config is not None


def test_init_with_config_object():
    config = OrchestratorConfig(
        tools={},
        memory=MagicMock(),
        context_manager=MagicMock(),
    )
    orch = AgentOrchestrator(config=config)
    assert orch.config is config


def test_init_without_any_arg():
    """AgentOrchestrator() doit fonctionner (config vide + défauts)."""
    with patch(
        "agents.orchestrator.components.ToolRegistry"
    ):
        orch = AgentOrchestrator()
    assert orch is not None


# ---------------------------------------------------------------------------
# PROPRIÉTÉS DE FAÇADE
# ---------------------------------------------------------------------------


def test_state_property(minimal_orch):
    assert minimal_orch.state is not None
    assert hasattr(minimal_orch.state, "record_failure")


def test_patches_property(minimal_orch):
    assert minimal_orch.patches is not None
    assert hasattr(minimal_orch.patches, "set")


def test_components_property(minimal_orch):
    assert minimal_orch.components is not None


def test_properties_delegate_to_components(minimal_orch):
    # tools / memory / context_manager sont des propriétés
    assert minimal_orch.tools is minimal_orch.components.tools
    assert minimal_orch.memory is minimal_orch.components.memory
    assert minimal_orch.context_manager is minimal_orch.components.context_manager


# ---------------------------------------------------------------------------
# COMPATIBILITÉ ATTRIBUTS PRIVÉS
# ---------------------------------------------------------------------------


def test_compat_failure_history(minimal_orch):
    assert minimal_orch._failure_history == []
    minimal_orch.record_failure("p", "e", [])
    assert len(minimal_orch._failure_history) == 1


def test_compat_is_retry(minimal_orch):
    assert minimal_orch._is_retry is False
    minimal_orch.record_failure("p", "e", [])
    assert minimal_orch._is_retry is True


def test_compat_retry_count(minimal_orch):
    assert minimal_orch._retry_count == 0
    minimal_orch.record_failure("p", "e", [])
    assert minimal_orch._retry_count == 1


def test_compat_last_generated_patch(minimal_orch):
    assert minimal_orch._last_generated_patch is None
    minimal_orch.set_last_patch({"path": "x.py"})
    assert minimal_orch._last_generated_patch == {"path": "x.py"}


# ---------------------------------------------------------------------------
# FAÇADES MÉTHODES
# ---------------------------------------------------------------------------


def test_record_failure_success_roundtrip(minimal_orch):
    minimal_orch.record_failure("p", "e", [])
    minimal_orch.record_success()
    assert minimal_orch._failure_history == []


def test_set_get_clear_patch(minimal_orch, tmp_path):
    # Le patch file est dans le workspace du context_manager mocké
    # → on peut juste tester le roundtrip mémoire
    minimal_orch.set_last_patch({"path": "a.py"})
    assert minimal_orch.get_last_patch() == {"path": "a.py"}
    minimal_orch.clear_last_patch()
    # Le memory cache est vide, get() essaie le disque → None
    assert minimal_orch.get_last_patch() is None


def test_default_meta_facade(minimal_orch):
    meta = minimal_orch._default_meta()
    assert "rollback" in meta
    assert meta["rollback"] is False


def test_normalize_meta_facade(minimal_orch):
    meta = minimal_orch._normalize_meta({"rollback": True})
    assert meta["rollback"] is True
    assert meta["errors_detected"] == 0


# ---------------------------------------------------------------------------
# HEAVY MODEL
# ---------------------------------------------------------------------------


def test_is_heavy_model_no_model_manager(minimal_orch):
    assert minimal_orch._is_heavy_model() is False