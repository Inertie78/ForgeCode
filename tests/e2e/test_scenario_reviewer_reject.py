# tests/e2e/test_scenario_reviewer_reject.py

"""E2E scenario: reviewer rejects — documents a known bug.

Expected (long-term) behaviour:
    A rejected review should stop the plan with a rollback,
    like an edit failure does (see ``handle_execution_result``).

Current behaviour (bug):
    ``handle_review_step`` records the verdict in
    ``ctx.metadata["reviewer_verdict"]``, but
    ``planner_flow.execution_result`` reads
    ``meta_exec["review_result"]`` which is never populated.
    As a result, the pipeline treats the plan as successful
    even when the reviewer rejects it.

This test documents the *expected* behaviour as an executable
spec (``xfail(strict=True)``). When the pipeline is fixed to
propagate the verdict, the xfail will start failing, forcing
us to update the test and remove the marker.

Tracked in: journal.md (bloc 15) — reviewer verdict not enforced.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from forgecode.agents.orchestrator.base import AgentOrchestrator

from ._fake_llm import (
    PLANNER_PLAN_AST_RENAME,
    REVIEWER_REJECT,
)


@pytest.mark.xfail(
    strict=True,
    reason=(
        "Known bug: reviewer verdict is recorded but not "
        "enforced by the pipeline. Remove this marker once "
        "planner_flow.execution_result consumes the verdict."
    ),
)
@pytest.mark.asyncio
async def test_reviewer_reject_triggers_rollback(
    e2e_orchestrator: AgentOrchestrator,
    e2e_ctx,
    e2e_workspace: Path,
    e2e_fake_manager,
) -> None:
    """A rejected review must roll back the workspace (expected)."""
    e2e_fake_manager.set_response(
        "planner", PLANNER_PLAN_AST_RENAME
    )
    e2e_fake_manager.set_response("reviewer", REVIEWER_REJECT)
    e2e_ctx.user_input = "Rename foo to bar (reviewer will reject)"

    result, meta = await e2e_orchestrator.handle_with_meta(e2e_ctx)

    # What the pipeline SHOULD do (currently it does not):
    assert meta.get("rollback") is True
    assert isinstance(result, dict)
    assert result.get("execution_stopped") is True

    # Workspace restored
    content = (e2e_workspace / "sample.py").read_text(encoding="utf-8")
    assert "def foo" in content
    assert "def bar" not in content

    # Verdict IS recorded (this part is true today, but the
    # rollback assertions above are what fails).
    verdict = e2e_ctx.metadata.get("reviewer_verdict")
    assert verdict is not None
    assert verdict.get("approve") is False
    assert verdict.get("issues") == ["missing docstring"]
