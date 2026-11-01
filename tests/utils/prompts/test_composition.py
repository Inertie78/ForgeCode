# tests/utils/prompts/test_composition.py

"""Unit tests for :meth:`PromptManager.compose`."""

from __future__ import annotations

from pathlib import Path

import pytest

from typing import Any

from forgecode.agents.core.base_agent import AgentContext
from forgecode.utils.prompts.manager import PromptManager
from forgecode.utils.templates.engine import TemplateEngine


# ----------------------------------------------------------------------
# Fixtures
# ----------------------------------------------------------------------

def _ctx(**overrides: Any) -> AgentContext:
    """Build an AgentContext covering every required field."""
    base: dict[str, Any] = dict(
        user_input="do the thing",
        history=[],
        workspace_root="/ws",
        metadata={},
    )
    base.update(overrides)
    return AgentContext(**base)


def _manager(tmp_path: Path, template_body: str) -> PromptManager:
    """Build a PromptManager whose engine reads templates from tmp_path."""
    (tmp_path / "t.md").write_text(template_body, encoding="utf-8")
    engine = TemplateEngine(base_paths=[str(tmp_path)])
    return PromptManager(template_engine=engine)


# ----------------------------------------------------------------------
# Spec cases (chantier 2)
# ----------------------------------------------------------------------


def test_compose_minimal_ctx_empty_vars(tmp_path: Path) -> None:
    """Empty context → empty variables, no crash."""
    manager = _manager(
        tmp_path, "G={{goal}}|C={{context}}|T={{tools}}|M={{memory}}"
    )
    out = manager.compose(
        "t", _ctx(user_input="hi", workspace_root="", metadata={})
    )
    assert out == "G=hi|C=|T=|M="


def test_compose_rich_ctx(tmp_path: Path) -> None:
    """Rich context → properly formatted variables."""
    manager = _manager(
        tmp_path, "G={{goal}}|C={{context}}|T={{tools}}|M={{memory}}"
    )
    ctx = _ctx(
        user_input="build",
        workspace_root="/ws",
        metadata={"files": ["a.py", "b.py"]},
    )
    out = manager.compose(
        "t", ctx, tools=["read_file", "write_file"], memory="summary"
    )
    assert out == "G=build|C=a.py\nb.py|T=read_file\nwrite_file|M=summary"


def test_compose_prompt_without_variables(tmp_path: Path) -> None:
    """A static prompt renders unchanged."""
    manager = _manager(tmp_path, "STATIC")
    assert manager.compose("t", _ctx()) == "STATIC"


def test_compose_deterministic(tmp_path: Path) -> None:
    """Same inputs → identical outputs."""
    manager = _manager(tmp_path, "G={{goal}}|T={{tools}}")
    ctx = _ctx()
    first = manager.compose("t", ctx, tools=["x"])
    second = manager.compose("t", ctx, tools=["x"])
    assert first == second


# ----------------------------------------------------------------------
# D6 — integration test on a real (non-mocked) AgentContext
# ----------------------------------------------------------------------


def test_compose_on_real_agent_context() -> None:
    """compose must accept a real AgentContext and never raise."""
    manager = PromptManager()
    ctx = AgentContext(
        user_input="x",
        history=[],
        workspace_root="/",
        metadata={},
    )
    out = manager.compose("nonexistent_template_xyz", ctx)
    # Missing templates yield a marker string, not an exception.
    assert isinstance(out, str)
    assert "TEMPLATE NOT FOUND" in out


# ----------------------------------------------------------------------
# Extraction helpers
# ----------------------------------------------------------------------


@pytest.mark.parametrize(
    ("ctx_factory", "expected"),
    [
        (lambda: _ctx(user_input="x"), "x"),
        (lambda: _ctx(user_input=""), ""),
    ],
)
def test_extract_goal(ctx_factory, expected: str) -> None:
    assert PromptManager._extract_goal(ctx_factory()) == expected


@pytest.mark.parametrize(
    ("ctx_factory", "expected"),
    [
        (lambda: _ctx(metadata={"files": ["a", "b"]}), "a\nb"),
        (lambda: _ctx(metadata={}, workspace_root="/ws"), "/ws"),
        (lambda: _ctx(metadata={}, workspace_root=""), ""),
    ],
)
def test_extract_context(ctx_factory, expected: str) -> None:
    assert PromptManager._extract_context(ctx_factory()) == expected


@pytest.mark.parametrize(
    ("tools", "expected"),
    [
        (None, ""),
        ([], ""),
        (["a"], "a"),
        (["a", "b"], "a\nb"),
    ],
)
def test_extract_tools(tools, expected: str) -> None:
    assert PromptManager._extract_tools(tools) == expected


@pytest.mark.parametrize(
    ("memory", "expected"),
    [
        (None, ""),
        ("", ""),
        ("memo", "memo"),
    ],
)
def test_extract_memory(memory, expected: str) -> None:
    assert PromptManager._extract_memory(memory) == expected
