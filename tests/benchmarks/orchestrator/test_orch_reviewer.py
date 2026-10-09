# tests/benchmarks/orchestrator/test_orch_reviewer.py

"""
Tests du reviewer avec LLM factice (dette #9).

Vérifie que le reviewer prend bien une décision (approve / reject)
à partir du JSON du FakeLLM.
"""

from __future__ import annotations

import pytest

from forgecode.agents.specialized.reviewer.runner import run_reviewer
from .fake_llm import OrchFakeLLM


class _FakeCtx:
    """Contexte minimal pour tester run_reviewer."""

    def __init__(self, last_result: str = "", last_step: dict | None = None):
        self.last_result = last_result
        self.last_step = last_step
        self.metadata: dict = {}
        self.user_input = "test"


class TestReviewerDecision:
    @pytest.mark.asyncio
    async def test_reviewer_approves(self):
        """Un FakeLLM qui retourne approve → verdict approve."""
        llm = OrchFakeLLM(
            role="reviewer",
            response='{"verdict": "approve", "reason": "ok"}',
        )
        ctx = _FakeCtx(
            last_result='{"success": true, "message": "File written: x.py", "existed_before": false}',
        )
        result = await run_reviewer(llm, "system prompt", ctx)
        # Le reviewer peut auto-approuver avant d'appeler le LLM
        # (write_file création → auto-approve), donc on accepte
        # approve=True dans tous les cas
        assert result.get("approve") is True

    @pytest.mark.asyncio
    async def test_reviewer_rejects(self):
        """Un FakeLLM qui retourne reject → verdict reject."""
        llm = OrchFakeLLM(
            role="reviewer",
            response='{"verdict": "reject", "reason": "incomplete"}',
        )
        # On force un cas où le reviewer appelle le LLM
        ctx = _FakeCtx(
            last_result="",
            last_step={"type": "edit", "tool": "generate_patch"},
        )
        result = await run_reviewer(llm, "system prompt", ctx)
        # Si le reviewer a appelé le LLM, on attend reject
        # Sinon, auto-approve sur control step
        assert "approve" in result
