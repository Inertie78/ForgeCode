# tests/agents/orchestrator/test_components_procedural.py

"""Tests D34.2-03 : composition root de ``procedural_memory``."""

from __future__ import annotations

from unittest.mock import MagicMock, patch

import pytest

from forgecode.agents.orchestrator.components import OrchestratorComponents
from forgecode.agents.orchestrator.config import OrchestratorConfig


@pytest.fixture
def build_components(monkeypatch):
    """Construit ``OrchestratorComponents`` en neutralisant les builders lourds.

    On teste le câblage ``__init__`` → ``_build_procedural_memory`` sans
    charger ChromaDB / SBERT / agents.
    """

    def _build(config: OrchestratorConfig) -> OrchestratorComponents:
        for method in (
            "_build_context_manager",
            "_init_tools",
            "_build_patch_pipeline",
            "_build_agent_factory",
            "_build_agents",
            "_build_context_factory",
        ):
            monkeypatch.setattr(
                OrchestratorComponents, method, lambda self, _m=method: MagicMock(name=_m)
            )
        return OrchestratorComponents(config=config, runtime_settings={})

    return _build


def test_procedural_memory_none_by_default(build_components) -> None:
    """D34.2-03 : sans opt-in, pas de mémoire procédurale."""
    cfg = OrchestratorConfig()
    assert cfg.enable_procedural_memory is False
    assert cfg.procedural_memory is None
    comp = build_components(cfg)
    assert comp.procedural_memory is None


def test_procedural_memory_explicit_injection_wins(build_components) -> None:
    """D34.2-03 : config.procedural_memory prime sur la factory."""
    fake = MagicMock(name="fake_procedural")
    cfg = OrchestratorConfig(procedural_memory=fake, enable_procedural_memory=True)
    comp = build_components(cfg)
    assert comp.procedural_memory is fake


def test_procedural_memory_flag_on_builds_via_factory(build_components) -> None:
    """D34.2-03 : flag on → factory appelée."""
    sentinel = MagicMock(name="built_procedural")
    with patch(
        "forgecode.memory.procedural.build_default_procedural_memory",
        return_value=sentinel,
    ) as factory:
        cfg = OrchestratorConfig(enable_procedural_memory=True)
        comp = build_components(cfg)
    factory.assert_called_once()
    assert comp.procedural_memory is sentinel


def test_procedural_memory_flag_on_factory_failure_degrades(build_components, caplog) -> None:
    """D34.2-03 : factory lève → warning + None (pas d'exception)."""
    with patch(
        "forgecode.memory.procedural.build_default_procedural_memory",
        side_effect=ImportError("sentence-transformers missing"),
    ):
        cfg = OrchestratorConfig(enable_procedural_memory=True)
        with caplog.at_level("WARNING"):
            comp = build_components(cfg)
    assert comp.procedural_memory is None
    assert any("procedural memory unavailable" in r.message for r in caplog.records)
