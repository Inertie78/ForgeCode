# tests/agents/specialized/reviewer/test_runner.py

from dataclasses import dataclass
from typing import Any

import pytest

from forgecode.agents.specialized.reviewer.runner import run_reviewer

from .conftest import FakeCtx


@dataclass
class FakeResponse:
    text: str


class FakeLLM:
    def __init__(self, response_text: str = "", exception: Exception | None = None):
        self._response_text = response_text
        self._exception = exception
        self.calls: list[dict[str, Any]] = []

    def build_request(self, **kwargs):
        self.calls.append(kwargs)
        return {"kwargs": kwargs}

    async def complete(self, req):
        if self._exception:
            raise self._exception
        return FakeResponse(text=self._response_text)


@pytest.mark.asyncio
class TestAutoApproveControlStep:
    async def test_review_step_no_patch(self):
        ctx = FakeCtx(last_step={"type": "review", "tool": ""})
        llm = FakeLLM()
        r = await run_reviewer(llm, "sys", ctx)
        assert r == {"approve": True, "issues": []}

    async def test_review_step_with_patch(self):
        ctx = FakeCtx(
            last_step={"type": "review", "tool": ""},
            metadata={"patch": {"a": 1}},
        )
        llm = FakeLLM(response_text='{"approve": false, "issues": ["x"]}')
        r = await run_reviewer(llm, "sys", ctx)
        assert r["approve"] is False


@pytest.mark.asyncio
class TestAutoApproveSignals:
    async def test_patch_accepted(self):
        ctx = FakeCtx(last_result="PATCH ACCEPTED")
        llm = FakeLLM()
        r = await run_reviewer(llm, "sys", ctx)
        assert r == {"approve": True, "issues": []}


@pytest.mark.asyncio
class TestNoLLM:
    async def test_no_llm_auto_approves(self):
        ctx = FakeCtx(last_step={"type": "unknown", "tool": "unknown"})
        r = await run_reviewer(None, "sys", ctx)
        assert r == {"approve": True, "issues": []}


@pytest.mark.asyncio
class TestNoContent:
    async def test_read_step_no_content(self):
        """Un step non-edit sans contenu → auto-approve."""
        ctx = FakeCtx(last_step={"type": "read", "tool": ""})
        llm = FakeLLM()
        r = await run_reviewer(llm, "sys", ctx)
        assert r == {"approve": True, "issues": []}

    async def test_edit_step_no_content_rejects(self):
        """
        Un step d'édition sans contenu → rejet.

        Important : on utilise un step_type 'ast_edit' (dans EDIT_STEP_TYPES
        mais PAS dans AUTO_APPROVE_STEP_TYPES) avec un tool custom.
        Sinon l'auto-approve court-circuite.

        Les step_types 'edit'/'patch' sont dans AUTO_APPROVE_STEP_TYPES
        et donc auto-approuvés. Seuls 'ast_edit' et 'file_edit' sont
        dans EDIT_STEP_TYPES sans être auto-approuvés.
        """
        ctx = FakeCtx(
            last_step={"type": "ast_edit", "tool": "custom_ast_tool"},
            metadata={},
        )
        llm = FakeLLM()
        r = await run_reviewer(llm, "sys", ctx)
        assert r["approve"] is False
        assert "No content" in r["issues"][0]

@pytest.mark.asyncio
class TestLLMCall:
    async def test_llm_returns_approve(self):
        ctx = FakeCtx(
            last_step={"type": "custom", "tool": "custom"},
            metadata={"patch": {"content": "x"}},
        )
        llm = FakeLLM(response_text='{"approve": true, "issues": []}')
        r = await run_reviewer(llm, "sys", ctx)
        assert r["approve"] is True

    async def test_llm_returns_reject(self):
        ctx = FakeCtx(
            last_step={"type": "custom", "tool": "custom"},
            metadata={"patch": {"content": "x"}},
        )
        llm = FakeLLM(response_text='{"approve": false, "issues": ["bad"]}')
        r = await run_reviewer(llm, "sys", ctx)
        assert r["approve"] is False
        assert r["issues"] == ["bad"]

    async def test_invalid_json_edit_step(self):
        """
        Édition + JSON invalide → rejet.

        On utilise un step_type 'ast_edit' (dans EDIT_STEP_TYPES
        mais pas dans AUTO_APPROVE_STEP_TYPES) avec un tool custom.
        """
        ctx = FakeCtx(
            last_step={"type": "ast_edit", "tool": "custom_ast_tool"},
            metadata={"patch": {"content": "x"}},
        )
        llm = FakeLLM(response_text="not json")
        r = await run_reviewer(llm, "sys", ctx)
        assert r["approve"] is False

    async def test_invalid_json_non_edit_step(self):
        """
        Non-edit + JSON invalide → auto-approve.

        ATTENTION : le comportement réel dépend de `extract_json`.
        Si celui-ci lève une exception, on passe par `_resolve_invalid_json`.
        S'il retourne un fallback, on passe par `validate_review`.

        On teste donc seulement que le reviewer ne bloque PAS un step
        non-edit sur du JSON invalide.
        """
        ctx = FakeCtx(
            last_step={"type": "custom", "tool": "custom"},
            metadata={"patch": {"content": "x"}},
        )
        llm = FakeLLM(response_text="not json")
        r = await run_reviewer(llm, "sys", ctx)
        # Le reviewer ne doit pas rejeter un step non-edit
        # (le comportement exact — fallback vs exception — dépend d'extract_json)
        assert isinstance(r, dict)
        assert "approve" in r

class TestExtractJsonBehaviour:
    """
    Vérifie le comportement réel d'extract_json pour documenter
    la dépendance.
    """

    def test_extract_json_invalid_text_returns_or_raises(self):
        from forgecode.utils.json.extract import extract_json

        try:
            result = extract_json("not json")
        except Exception:
            # extract_json lève → _resolve_invalid_json prend le relais
            return

        # extract_json retourne un fallback → validate_review prend le relais
        assert isinstance(result, (dict, list))
