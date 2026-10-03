# tests/agents/specialized/reviewer/test_agent.py

from dataclasses import dataclass, field
from typing import Any

import pytest

from forgecode.agents.specialized.reviewer.agent import ReviewerAgent


# ---------------------------------------------------------
# Fakes (typés Any pour le duck typing volontaire)
# ---------------------------------------------------------

@dataclass
class FakeCtx:
    user_input: str = ""
    last_result: Any = ""
    last_step: Any = None
    metadata: dict[str, Any] = field(default_factory=dict)
    workspace_root: str = "."


@dataclass
class FakeResponse:
    text: str


class FakeLLM:
    def __init__(self, response_text: str = ""):
        self._response_text = response_text

    def build_request(self, **kwargs):
        return {"kwargs": kwargs}

    async def complete(self, req):
        return FakeResponse(text=self._response_text)


class FakePromptLoader:
    """Remplace PromptLoader pour ne pas lire de fichier .md."""

    def __init__(self, *args, **kwargs):
        pass

    def load(self, name: str) -> str:
        return f"system prompt for {name}"


class FakeMemory:
    """Mémoire vide pour l'agent."""

    pass


# ---------------------------------------------------------
# Fixtures (retournent Any pour Pylance)
# ---------------------------------------------------------

@pytest.fixture
def agent(monkeypatch) -> Any:
    monkeypatch.setattr(
        "forgecode.agents.specialized.reviewer.agent.PromptLoader",
        FakePromptLoader,
    )
    return ReviewerAgent(
        llm=FakeLLM(),          # type: ignore[arg-type]
        tools={},
        memory=FakeMemory(),    # type: ignore[arg-type]
    )


# ---------------------------------------------------------
# Tests
# ---------------------------------------------------------

class TestInit:
    def test_attributes(self, agent: Any):
        assert agent.name == "ReviewerAgent"
        assert agent.role == "reviewer"
        assert isinstance(agent.system_prompt, str)
        assert "reviewer_agent.md" in agent.system_prompt


class TestDelegatedMethods:
    """Les méthodes privées doivent déléguer aux modules."""

    def test_get_step_info_delegates(self, agent: Any):
        ctx = FakeCtx(last_step={"type": "read", "tool": ""})
        assert agent._get_step_info(ctx) == ("read", "")

    def test_should_auto_approve_delegates(self, agent: Any):
        ctx = FakeCtx(last_step={"type": "read", "tool": ""})
        assert agent._should_auto_approve(ctx) is True

    def test_get_review_content_delegates(self, agent: Any):
        ctx = FakeCtx(metadata={"patch": {"a": 1}})
        r = agent._get_review_content(ctx)
        assert r is not None
        assert '"a": 1' in r


@pytest.mark.asyncio
class TestRun:
    async def test_auto_approve_control_step(self, agent: Any):
        ctx = FakeCtx(last_step={"type": "review", "tool": ""})
        r = await agent.run(ctx)
        assert r == {"approve": True, "issues": []}

    async def test_auto_approve_by_step_type(self, agent: Any):
        ctx = FakeCtx(last_step={"type": "read", "tool": ""})
        r = await agent.run(ctx)
        assert r == {"approve": True, "issues": []}

    async def test_llm_review(self, agent: Any):
        agent.llm = FakeLLM(
            response_text='{"approve": false, "issues": ["bad code"]}'
        )
        # On utilise un step/tool NON auto-approuvé pour forcer l'appel LLM.
        # write_file est dans AUTO_APPROVE_TOOLS → ne convient pas.
        ctx = FakeCtx(
            last_step={"type": "custom_tool", "tool": "custom_tool"},
            metadata={"patch": {"content": "x"}},
        )
        r = await agent.run(ctx)
        assert r["approve"] is False
        assert r["issues"] == ["bad code"]

    async def test_no_llm_auto_approves(self, agent: Any):
        agent.llm = None
        ctx = FakeCtx(
            last_step={"type": "unknown", "tool": "unknown"},
        )
        r = await agent.run(ctx)
        assert r == {"approve": True, "issues": []}


# ---------------------------------------------------------
# Exports (validate_review vit dans models.py, pas dans agent.py)
# ---------------------------------------------------------

class TestValidateReviewFromPackage:
    """validate_review est accessible depuis le package, pas agent."""

    def test_validate_review_from_package(self):
        from forgecode.agents.specialized.reviewer import validate_review
        r = validate_review({"approve": True})
        assert r["approve"] is True

    def test_validate_review_from_models(self):
        from forgecode.agents.specialized.reviewer.models import validate_review
        r = validate_review({"approve": False, "issues": ["x"]})
        assert r["approve"] is False
        assert r["issues"] == ["x"]


class TestPackageExports:
    def test_import_from_package(self):
        from forgecode.agents.specialized.reviewer import ReviewerAgent, validate_review

        assert ReviewerAgent is not None
        assert validate_review is not None

    def test_all(self):
        import forgecode.agents.specialized.reviewer as reviewer

        assert "ReviewerAgent" in reviewer.__all__
        assert "validate_review" in reviewer.__all__
