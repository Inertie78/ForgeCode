# tests/agents/orchestrator/planner_flow/test_semantic_gate.py

"""Unit tests for the semantic gate in autonomous_bridge.

The gate is the only place where ``approved`` (tests green + review
approved) is filtered through ``SemanticEvaluator.evaluate()``.

Strategy: mock ``SemanticEvaluator.evaluate`` (the contract), not the
LLM (covered by bloc 32). Mock ``execute_plan`` and
``handle_execution_result`` to drive the bridge to the ``approved``
branch without reimplementing the executor.
"""

from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from forgecode.agents.orchestrator.planner_flow import (
    autonomous_bridge,
)
from forgecode.agents.orchestrator.planner_flow.execution_result import (
    extract_diff,
)
from forgecode.core.exceptions import LLMError
from forgecode.core.planning.evaluation import (
    EvaluationError,
    EvaluationResult,
)
from forgecode.core.planning.plan import Plan, PlanStep


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------


def _make_orch() -> SimpleNamespace:
    """Build a minimal orchestrator double accepted by the bridge."""
    state = SimpleNamespace(
        record_revision=MagicMock(),
        reset_revisions=MagicMock(),
    )
    config = SimpleNamespace(
        workspace_root="/tmp/workspace",
        use_autonomous_planner=True,
    )
    return SimpleNamespace(
        llm=MagicMock(name="llm"),
        state=state,
        config=config,
    )


def _make_ctx(user_input: str = "Add --verbose to doctor") -> SimpleNamespace:
    return SimpleNamespace(user_input=user_input, data={})


def _make_plan() -> Plan:
    """Build a minimal complete Plan for the bridge tests."""
    step = PlanStep(
        id=1,
        description="edit parser",
        files=("src/parser.py",),
        success_criteria="--verbose flag accepted",
    )
    return Plan(
        objective="Add --verbose to doctor",
        steps=(step,),
        is_complete=True,
        rationale="ok",
    )


def _approved_verdict() -> EvaluationResult:
    return EvaluationResult(
        satisfied=True,
        reasons=("diff matches objective",),
        confidence=0.9,
        examples_run=(),
    )


def _rejected_verdict() -> EvaluationResult:
    return EvaluationResult(
        satisfied=False,
        reasons=("missing --verbose flag", "no test added"),
        confidence=0.8,
        examples_run=(),
    )


# ---------------------------------------------------------------------------
# extract_diff (D23)
# ---------------------------------------------------------------------------


def test_extract_diff_reads_diff_key() -> None:
    assert extract_diff({"diff": "--- a\n+++ b\n"}) == "--- a\n+++ b\n"


def test_extract_diff_falls_back_to_patch() -> None:
    assert extract_diff({"patch": "p"}) == "p"


def test_extract_diff_prefers_diff_over_patch() -> None:
    assert extract_diff({"diff": "d", "patch": "p"}) == "d"


def test_extract_diff_empty_when_missing() -> None:
    # Journal bloc 32 D15: non-editing steps legitimately have no diff.
    assert extract_diff({}) == ""


def test_extract_diff_ignores_non_string() -> None:
    assert extract_diff({"diff": None}) == ""
    assert extract_diff({"diff": 123}) == ""
    assert extract_diff({"diff": ["a"]}) == ""


# ---------------------------------------------------------------------------
# Gate behaviour (D21 / D22 / D26)
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_approved_with_satisfied_true_returns_terminal() -> None:
    orch = _make_orch()
    ctx = _make_ctx()
    plan = _make_plan()
    meta: dict = {}

    evaluator = MagicMock()
    evaluator.evaluate = AsyncMock(return_value=_approved_verdict())

    with (
        patch.object(
            autonomous_bridge, "prepare_plan", return_value=(plan, None)
        ),
        patch.object(
            autonomous_bridge,
            "inject_reads_before_edits",
            side_effect=lambda p: p,
        ),
        patch.object(
            autonomous_bridge,
            "ensure_review_step",
            side_effect=lambda p: p,
        ),
        patch.object(
            autonomous_bridge,
            "execute_plan",
            new=AsyncMock(return_value=("result", {"diff": "d"})),
        ),
        patch.object(
            autonomous_bridge,
            "handle_execution_result",
            return_value=("approved", "result"),
        ),
    ):
        status, result, failure = await autonomous_bridge._execute_round(
            orch, ctx, plan, meta, evaluator, "obj", Path("/tmp")
        )

    assert status == "return"
    assert failure is None
    assert result == ("result", meta)
    evaluator.evaluate.assert_awaited_once()


@pytest.mark.asyncio
async def test_approved_with_satisfied_false_triggers_retry() -> None:
    orch = _make_orch()
    ctx = _make_ctx()
    plan = _make_plan()
    meta: dict = {}

    evaluator = MagicMock()
    evaluator.evaluate = AsyncMock(return_value=_rejected_verdict())

    with (
        patch.object(
            autonomous_bridge, "prepare_plan", return_value=(plan, None)
        ),
        patch.object(
            autonomous_bridge,
            "inject_reads_before_edits",
            side_effect=lambda p: p,
        ),
        patch.object(
            autonomous_bridge,
            "ensure_review_step",
            side_effect=lambda p: p,
        ),
        patch.object(
            autonomous_bridge,
            "execute_plan",
            new=AsyncMock(return_value=("result", {"diff": "d"})),
        ),
        patch.object(
            autonomous_bridge,
            "handle_execution_result",
            return_value=("approved", "result"),
        ),
    ):
        status, result, failure = await autonomous_bridge._execute_round(
            orch, ctx, plan, meta, evaluator, "obj", Path("/tmp")
        )

    assert status == "retry"
    assert result is None
    assert failure is not None
    assert "semantic evaluation rejected" in failure
    assert "missing --verbose flag" in failure
    assert "no test added" in failure


@pytest.mark.asyncio
async def test_evaluation_llm_error_escalates() -> None:
    orch = _make_orch()
    ctx = _make_ctx()
    plan = _make_plan()
    meta: dict = {}

    evaluator = MagicMock()
    evaluator.evaluate = AsyncMock(side_effect=LLMError("LLM is mute"))

    with (
        patch.object(
            autonomous_bridge, "prepare_plan", return_value=(plan, None)
        ),
        patch.object(
            autonomous_bridge,
            "inject_reads_before_edits",
            side_effect=lambda p: p,
        ),
        patch.object(
            autonomous_bridge,
            "ensure_review_step",
            side_effect=lambda p: p,
        ),
        patch.object(
            autonomous_bridge,
            "execute_plan",
            new=AsyncMock(return_value=("result", {"diff": "d"})),
        ),
        patch.object(
            autonomous_bridge,
            "handle_execution_result",
            return_value=("approved", "result"),
        ),
    ):
        status, _result, failure = await autonomous_bridge._execute_round(
            orch, ctx, plan, meta, evaluator, "obj", Path("/tmp")
        )

    assert status == "return"
    assert failure is None
    assert meta["escalation"]["reason"] == "evaluation_failed"


@pytest.mark.asyncio
async def test_evaluation_error_escalates() -> None:
    orch = _make_orch()
    ctx = _make_ctx()
    plan = _make_plan()
    meta: dict = {}

    evaluator = MagicMock()
    evaluator.evaluate = AsyncMock(
        side_effect=EvaluationError("missing field 'satisfied'")
    )

    with (
        patch.object(
            autonomous_bridge, "prepare_plan", return_value=(plan, None)
        ),
        patch.object(
            autonomous_bridge,
            "inject_reads_before_edits",
            side_effect=lambda p: p,
        ),
        patch.object(
            autonomous_bridge,
            "ensure_review_step",
            side_effect=lambda p: p,
        ),
        patch.object(
            autonomous_bridge,
            "execute_plan",
            new=AsyncMock(return_value=("result", {"diff": "d"})),
        ),
        patch.object(
            autonomous_bridge,
            "handle_execution_result",
            return_value=("approved", "result"),
        ),
    ):
        status, _result, failure = await autonomous_bridge._execute_round(
            orch, ctx, plan, meta, evaluator, "obj", Path("/tmp")
        )

    assert status == "return"
    assert failure is None
    assert meta["escalation"]["reason"] == "evaluation_failed"


# ---------------------------------------------------------------------------
# Wiring (D24) — workspace passed through to evaluate()
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_workspace_passed_to_evaluator() -> None:
    orch = _make_orch()
    ctx = _make_ctx()
    plan = _make_plan()
    meta: dict = {}

    evaluator = MagicMock()
    evaluator.evaluate = AsyncMock(return_value=_approved_verdict())
    workspace = Path("/tmp/workspace")

    with (
        patch.object(
            autonomous_bridge, "prepare_plan", return_value=(plan, None)
        ),
        patch.object(
            autonomous_bridge,
            "inject_reads_before_edits",
            side_effect=lambda p: p,
        ),
        patch.object(
            autonomous_bridge,
            "ensure_review_step",
            side_effect=lambda p: p,
        ),
        patch.object(
            autonomous_bridge,
            "execute_plan",
            new=AsyncMock(return_value=("result", {"diff": "d"})),
        ),
        patch.object(
            autonomous_bridge,
            "handle_execution_result",
            return_value=("approved", "result"),
        ),
    ):
        await autonomous_bridge._execute_round(
            orch, ctx, plan, meta, evaluator, "obj", workspace
        )

    kwargs = evaluator.evaluate.await_args.kwargs
    assert kwargs["workspace"] == workspace
    assert kwargs["objective"] == "obj"
    assert kwargs["diff"] == "d"
    assert kwargs["tests_passed"] is True
