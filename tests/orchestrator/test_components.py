# tests/agents/orchestrator/test_components.py

from __future__ import annotations

from unittest.mock import MagicMock

import pytest

from forgecode.agents.orchestrator.components import OrchestratorComponents
from forgecode.agents.orchestrator.config import OrchestratorConfig


# ---------------------------------------------------------------------------
# Utilise config avec tools injectés pour éviter le ToolRegistry réel
# ---------------------------------------------------------------------------


@pytest.fixture
def minimal_config():
    return OrchestratorConfig(
        llm=None,
        tools={},                    # évite ToolRegistry
        memory=MagicMock(),
        context_manager=MagicMock(),
        model_manager=None,
    )


@pytest.fixture
def runtime_settings():
    return {
        "performance": {
            "max_parallel_agents": 2,
            "default_temperature": 0.3,
        },
    }


# ---------------------------------------------------------------------------
# INIT
# ---------------------------------------------------------------------------


def test_components_use_injected_tools(minimal_config, runtime_settings):
    components = OrchestratorComponents(minimal_config, runtime_settings)

    assert components.tools == {}
    assert components.config is minimal_config


def test_components_use_injected_memory(minimal_config, runtime_settings):
    components = OrchestratorComponents(minimal_config, runtime_settings)

    assert components.memory is minimal_config.memory


def test_components_use_injected_context_manager(
    minimal_config, runtime_settings
):
    components = OrchestratorComponents(minimal_config, runtime_settings)

    assert components.context_manager is minimal_config.context_manager


# ---------------------------------------------------------------------------
# AGENTS
# ---------------------------------------------------------------------------


def test_components_create_all_agents(minimal_config, runtime_settings):
    # Mock AgentFactory pour éviter les vraies dépendances
    import forgecode.agents.orchestrator.components as comp_mod

    factory_mock = MagicMock()
    factory_mock.create_planner.return_value = "planner"
    factory_mock.create_analysis.return_value = "analysis"
    factory_mock.create_coding.return_value = "coding"
    factory_mock.create_debugger.return_value = "debugger"
    factory_mock.create_reviewer.return_value = "reviewer"
    factory_mock.create_reviewer_strict.return_value = "reviewer_strict"
    factory_mock.create_architect.return_value = "architect"

    with pytest.MonkeyPatch.context() as mp:
        mp.setattr(
            comp_mod,
            "AgentFactory",
            lambda **kwargs: factory_mock,
        )

        components = OrchestratorComponents(
            minimal_config, runtime_settings
        )

    assert components.agents["planner"] == "planner"
    assert components.agents["coding"] == "coding"
    assert components.agents["debugger"] == "debugger"
    assert components.agents["reviewer"] == "reviewer"
    assert components.agents["reviewer_strict"] == "reviewer_strict"
    assert components.agents["architect"] == "architect"


def test_components_respect_injected_agents(runtime_settings):
    """Si l'utilisateur injecte un planner, on ne le recrée pas."""
    import forgecode.agents.orchestrator.components as comp_mod

    custom_planner = MagicMock()
    config = OrchestratorConfig(
        tools={},
        memory=MagicMock(),
        context_manager=MagicMock(),
        planner=custom_planner,
    )

    factory_mock = MagicMock()
    factory_mock.create_analysis.return_value = "analysis"
    factory_mock.create_coding.return_value = "coding"
    factory_mock.create_debugger.return_value = "debugger"
    factory_mock.create_reviewer.return_value = "reviewer"
    factory_mock.create_reviewer_strict.return_value = "reviewer_strict"
    factory_mock.create_architect.return_value = "architect"

    with pytest.MonkeyPatch.context() as mp:
        mp.setattr(
            comp_mod,
            "AgentFactory",
            lambda **kwargs: factory_mock,
        )

        components = OrchestratorComponents(config, runtime_settings)

    # Le planner injecté est utilisé
    assert components.agents["planner"] is custom_planner
    # create_planner n'a PAS été appelé
    factory_mock.create_planner.assert_not_called()
