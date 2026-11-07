# tests/e2e/test_scenario_reviewer_accept.py

"""E2E scenario: reviewer approves and records its verdict.

Contract verified:
    The reviewer step (auto-injected by ``ensure_review_step``)
    runs the real ``handle_review_step``, calls the LLM, and
    records the verdict in ``ctx.metadata["reviewer_verdict"]``.

    Note: ``handle_execution_result`` in ``planner_flow`` does
    NOT currently consume ``reviewer_verdict`` (it reads
    ``meta_exec["review_result"]``, which is never populated).
    So the plan always terminates normally regardless of the
    verdict. This test asserts only the *recorded* verdict, which
    is the real observable behaviour of the system today.

If the reviewer stops running or stops recording its verdict,
the test fails.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from forgecode.agents.orchestrator.base import AgentOrchestrator

from ._fake_llm import (
    PLANNER_PLAN_AST_RENAME,
    REVIEWER_APPROVE,
)


@pytest.mark.asyncio
async def test_reviewer_approve_recorded_in_ctx_metadata(
    e2e_orchestrator: AgentOrchestrator,
    e2e_ctx,
    e2e_workspace: Path,
    e2e_fake_manager,
) -> None:
    """Reviewer verdict (approve) is recorded in ctx.metadata."""
    e2e_fake_manager.set_response(
        "planner", PLANNER_PLAN_AST_RENAME
    )
    e2e_fake_manager.set_response("reviewer", REVIEWER_APPROVE)
    e2e_ctx.user_input = "Rename foo to bar, then get approval"

    _, meta = await e2e_orchestrator.handle_with_meta(e2e_ctx)

    verdict = e2e_ctx.metadata.get("reviewer_verdict")
    assert verdict is not None
    assert verdict.get("approve") is True
    assert verdict.get("issues") == []

    assert meta.get("rollback") is False
    assert "def bar" in (
        e2e_workspace / "sample.py"
    ).read_text(encoding="utf-8")
