# tests/agents/orchestrator/test_config.py

from __future__ import annotations

from forgecode.agents.orchestrator.config import OrchestratorConfig


def test_default_values():
    config = OrchestratorConfig()

    assert config.llm is None
    assert config.tools is None
    assert config.memory is None
    assert config.workspace_root == "workspace"
    assert config.min_score == 80
    assert config.context_manager is None
    assert config.model_manager is None


def test_custom_values():
    config = OrchestratorConfig(
        llm="my-llm",
        tools="my-tools",
        workspace_root="/tmp/ws",
        min_score=95,
    )

    assert config.llm == "my-llm"
    assert config.tools == "my-tools"
    assert config.workspace_root == "/tmp/ws"
    assert config.min_score == 95


def test_as_dict():
    config = OrchestratorConfig(llm="x", min_score=70)
    d = config.as_dict()

    assert d["llm"] == "x"
    assert d["min_score"] == 70
    assert "tools" in d
    assert "workspace_root" in d


def test_is_dataclass():
    import dataclasses
    assert dataclasses.is_dataclass(OrchestratorConfig)
