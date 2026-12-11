# tests/agents/orchestrator/planner_flow/test_autonomous_bridge_loop.py

"""Loop-level tests for run_autonomous_iteration.

These tests exercise the revision loop end-to-end (with
SemanticEvaluator mocked at the contract level) and the integration
e2e path (D27).

The gate itself (``_execute_round`` + ``_semantic_gate``) is covered
by ``test_semantic_gate.py``; this file covers the loop that decides
whether to retry, escalate, or close.
"""

from __future__ import annotations

from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from forgecode.agents.orchestrator.planner_flow import (
    autonomous_bridge,
)
from forgecode.core.planning.autonomous_planner import _MAX_REVISIONS
from forgecode.core.planning.evaluation import EvaluationResult
from forgecode.core.planning.plan import Plan, PlanStep


# ---------------------------------------------------------------------------
# Fixtures (local — deliberately not shared with test_semantic_gate.py)
# ---------------------------------------------------------------------------


def _make_orch() -> SimpleNamespace:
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


def _rejected_verdict() -> EvaluationResult:
    return EvaluationResult(
        satisfied=False,
        reasons=("missing --verbose flag",),
        confidence=0.8,
        examples_run=(),
    )


# ---------------------------------------------------------------------------
# Loop tests
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_satisfied_false_after_retry_exhausted_escalates() -> None:
    """If satisfied=False persists through every revision, escalate."""
    orch = _make_orch()
    ctx = _make_ctx()
    plan = _make_plan()

    with (
        patch.object(
            autonomous_bridge, "AutonomousPlanner"
        ) as planner_cls,
        patch.object(
            autonomous_bridge, "SemanticEvaluator"
        ) as evaluator_cls,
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
        planner = planner_cls.return_value
        planner.plan = AsyncMock(return_value=plan)
        planner.revise = AsyncMock(return_value=plan)
        evaluator_cls.return_value.evaluate = AsyncMock(
            return_value=_rejected_verdict()
        )

        status, (_message, meta) = (
            await autonomous_bridge.run_autonomous_iteration(
                orch, ctx, iteration=1, meta={}
            )
        )

    assert status == "return"
    assert meta["escalation"]["reason"] == "max_revisions_exceeded"
    assert "missing --verbose flag" in meta["escalation"]["detail"]

    # One initial plan + (_MAX_REVISIONS - 1) revise calls (the first
    # pass through the loop has failure=None, so no revise).
    assert planner.plan.await_count == 1
    assert planner.revise.await_count == _MAX_REVISIONS - 1


@pytest.mark.asyncio
async def test_satisfied_true_on_first_revision_closes() -> None:
    """Initial plan rejected semantically, revised plan satisfied."""
    orch = _make_orch()
    ctx = _make_ctx()
    plan = _make_plan()

    rejected = EvaluationResult(
        satisfied=False,
        reasons=("missing --verbose flag",),
        confidence=0.8,
        examples_run=(),
    )
    approved = EvaluationResult(
        satisfied=True,
        reasons=("diff matches objective",),
        confidence=0.9,
        examples_run=(),
    )

    with (
        patch.object(
            autonomous_bridge, "AutonomousPlanner"
        ) as planner_cls,
        patch.object(
            autonomous_bridge, "SemanticEvaluator"
        ) as evaluator_cls,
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
        planner = planner_cls.return_value
        planner.plan = AsyncMock(return_value=plan)
        planner.revise = AsyncMock(return_value=plan)
        evaluator_cls.return_value.evaluate = AsyncMock(
            side_effect=[rejected, approved]
        )

        status, (_message, meta) = (
            await autonomous_bridge.run_autonomous_iteration(
                orch, ctx, iteration=1, meta={}
            )
        )

    assert status == "return"
    assert "escalation" not in meta
    assert planner.revise.await_count == 1
    orch.state.reset_revisions.assert_called_once()


@pytest.mark.asyncio
@pytest.mark.integration
async def test_e2e_real_llm_semantic_gate() -> None:
    """L3: real LLM end-to-end through the bridge.

    Requires a configured LLM. Skipped by default
    (``-m 'not integration'`` in addopts). Run with::

        pytest -m integration \\
            tests/agents/orchestrator/planner_flow/test_autonomous_bridge_loop.py

    This test is a **placeholder** wired to the integration marker so
    that the CI reports it as "skipped" rather than "missing". It
    will be filled when a real-LLM pytest fixture lands (see bloc 33
    journal, D27 + L3).
    """
    pytest.skip("L3 e2e real-LLM gate — awaiting real-LLM pytest fixture")

async def test_bridge_resolves_lazy_llm_from_model_manager(monkeypatch) -> None:
    """D34.3-05 : bridge résout LazyLLM si config.llm=None."""
    from forgecode.agents.orchestrator.planner_flow import autonomous_bridge as bridge_mod

    fake_manager = MagicMock()
    fake_manager.get_config_for_role.return_value = MagicMock()


    with patch("forgecode.models.core.lazy_llm.LazyLLM") as lazy_cls:
        lazy_cls.return_value = MagicMock()
        llm = bridge_mod._resolve_planner_llm(
            MagicMock(config=MagicMock(llm=None, model_manager=fake_manager))
        )
    assert llm is lazy_cls.return_value
    # D34.4-01 : le bridge résout le rôle 'planner' (pas 'coding')
    fake_manager.get_config_for_role.assert_called_once_with("planner")
