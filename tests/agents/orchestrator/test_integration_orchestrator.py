# tests/agents/orchestrator/test_integration_orchestrator.py

"""Integration tests for the AutonomousPlanner opt-in path.

These tests exercise :func:`run_iteration` with a minimal fake
orchestrator. They do NOT spin up a full :class:`AgentOrchestrator`
(too heavy for a unit test) — they verify the branch logic in
:mod:`iteration` and the escalation contract of
:mod:`autonomous_bridge`.
"""

from __future__ import annotations

from types import SimpleNamespace
from typing import Any
from unittest.mock import AsyncMock, MagicMock

import pytest

from forgecode.agents.orchestrator.planner_flow import iteration
from forgecode.core.planning.plan import Plan, PlanStep

# ---------------------------------------------------------------------------
# Test doubles for the semantic gate (bloc 33a)
# ---------------------------------------------------------------------------
#
# The real SemanticEvaluator calls ``await self._llm.complete(...)``.
# The bridge tests pass a MagicMock LLM, which cannot be awaited.
# These fakes replace SemanticEvaluator at the module level via
# monkeypatch when a test drives the bridge end-to-end.


class _ApprovingEvaluator:
    """Fake SemanticEvaluator that always reports satisfied=True."""

    async def evaluate(self, *_args, **_kwargs):
        from forgecode.core.planning.evaluation import EvaluationResult

        return EvaluationResult(
            satisfied=True,
            reasons=("fake: approved",),
            confidence=1.0,
            examples_run=(),
        )


class _RejectingEvaluator:
    """Fake SemanticEvaluator that always reports satisfied=False."""

    def __init__(self, reasons: tuple[str, ...] = ("fake: rejected",)):
        self._reasons = reasons

    async def evaluate(self, *_args, **_kwargs):
        from forgecode.core.planning.evaluation import EvaluationResult

        return EvaluationResult(
            satisfied=False,
            reasons=self._reasons,
            confidence=0.8,
            examples_run=(),
        )

# ----------------------------------------------------------------------
# Fixtures
# ----------------------------------------------------------------------


def _make_plan(*, is_complete: bool = True) -> Plan:
    return Plan(
        objective="Add `--verbose` to doctor.",
        steps=(
            PlanStep(
                id=0,
                description="Modify doctor.",
                files=("src/forgecode/cli/commands/doctor.py",),
                symbols=("doctor",),
                depends_on=(),
                success_criteria="`forgecode doctor --verbose` works.",
            ),
        ),
        is_complete=is_complete,
        rationale="Single-file change.",
    )


def _make_ctx() -> Any:
    return SimpleNamespace(
        user_input="Add --verbose to doctor",
        data={},
    )


def _make_orch(*, use_autonomous_planner: bool) -> Any:
    config = SimpleNamespace(
        workspace_root="/tmp/fake",
        use_autonomous_planner=use_autonomous_planner,
    )
    state = MagicMock()
    state.revision_count = 0
    return SimpleNamespace(
        config=config,
        llm=MagicMock(),
        state=state,
    )


# ----------------------------------------------------------------------
# Tests
# ----------------------------------------------------------------------


async def test_default_path_unchanged(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """With the flag absent/False, run_iteration uses generate_plan."""
    orch = _make_orch(use_autonomous_planner=False)
    ctx = _make_ctx()
    meta: dict[str, Any] = {"timeline": []}

    generate_plan_mock = AsyncMock(return_value=(None, {}))
    monkeypatch.setattr(
        iteration, "generate_plan", generate_plan_mock
    )

    status, _result = await iteration.run_iteration(orch, ctx, 1, meta)

    # The default path calls generate_plan; our mock returns None
    # which short-circuits to the "Invalid plan" terminal branch.
    generate_plan_mock.assert_awaited_once()
    assert status == "return"


async def test_opt_in_calls_autonomous_planner(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """With the flag True, run_iteration delegates to the bridge."""
    orch = _make_orch(use_autonomous_planner=True)
    ctx = _make_ctx()
    meta: dict[str, Any] = {"timeline": []}

    called: dict[str, Any] = {}

    async def fake_bridge(
        _orch_arg, _ctx_arg, _iteration_arg, meta_arg
    ):
        called["bridge"] = True
        return "return", ("bridge-result", meta_arg)

    monkeypatch.setattr(
        "forgecode.agents.orchestrator.planner_flow.autonomous_bridge"
        ".run_autonomous_iteration",
        fake_bridge,
    )

    status, result = await iteration.run_iteration(orch, ctx, 1, meta)

    assert called.get("bridge") is True
    assert status == "return"
    assert result == ("bridge-result", meta)


async def test_escalation_after_three_revisions(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Bridge escalates after the revision budget is exhausted."""
    from forgecode.agents.orchestrator.planner_flow import (
        autonomous_bridge as bridge_mod,
    )

    plan = _make_plan()

    class FakePlanner:
        def __init__(self, _llm: Any) -> None:
            pass

        async def plan(
            self, _objective: str, _workspace: Any
        ) -> Plan:
            return plan

        async def revise(
            self,
            plan_arg: Plan,
            failure: str,
            revision_number: int = 1,
        ) -> Plan:
            _ = (plan_arg, failure, revision_number)  # contract-only
            # Always returns an incomplete revised plan → escalation.
            return _make_plan(is_complete=False)

    fake_planner = FakePlanner(None)
    monkeypatch.setattr(
        bridge_mod,
        "AutonomousPlanner",
        lambda _llm, **_kw: fake_planner,
    )

    # Gate the semantic evaluator too: FakePlanner already drives the
    # loop; the real SemanticEvaluator would call the MagicMock LLM.
    monkeypatch.setattr(
        bridge_mod,
        "SemanticEvaluator",
        lambda _llm: _ApprovingEvaluator(),
    )

    async def fake_execute(_orch, _prepared, _ctx):
        return ("dummy-result", {"timeline": []})

    def fake_handle(_result, _meta_exec, _ctx, _meta):
        return "fix_required", "dummy-result"

    monkeypatch.setattr(bridge_mod, "execute_plan", fake_execute)
    monkeypatch.setattr(
        bridge_mod, "handle_execution_result", fake_handle
    )

    def fake_prepare_plan(plan_dict, *, user_input):
        _ = user_input  # unused, kept for keyword-call compatibility
        return plan_dict, None

    monkeypatch.setattr(bridge_mod, "prepare_plan", fake_prepare_plan)

    monkeypatch.setattr(
        bridge_mod, "inject_reads_before_edits", lambda p: p
    )
    monkeypatch.setattr(
        bridge_mod, "ensure_review_step", lambda p: p
    )
    monkeypatch.setattr(
        bridge_mod, "merge_meta", lambda _m, _e: None
    )

    orch = _make_orch(use_autonomous_planner=True)
    ctx = _make_ctx()
    meta: dict[str, Any] = {"timeline": []}

    status, _result = await bridge_mod.run_autonomous_iteration(
        orch, ctx, 1, meta
    )

    assert status == "return"
    assert "escalation" in meta
    assert meta["escalation"]["reason"] == "revised_plan_incomplete"

async def test_rollback_on_failed_revision(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """A failing revision followed by a successful one returns success."""
    from forgecode.agents.orchestrator.planner_flow import (
        autonomous_bridge as bridge_mod,
    )

    plan = _make_plan()
    revised_once = _make_plan()

    class FakePlanner:
        def __init__(self, _llm: Any) -> None:
            self.revise_calls = 0

        async def plan(
            self, _objective: str, _workspace: Any
        ) -> Plan:
            return plan

        async def revise(
            self,
            plan_arg: Plan,
            failure: str,
            revision_number: int = 1,
        ) -> Plan:
            _ = (plan_arg, failure, revision_number)  # contract-only
            self.revise_calls += 1
            return revised_once

    fake_planner = FakePlanner(None)
    monkeypatch.setattr(
        bridge_mod,
        "AutonomousPlanner",
        lambda _llm, **_kw: fake_planner,
    )

    # Gate the semantic evaluator too: FakePlanner already drives
    # the loop; the real SemanticEvaluator would call the MagicMock
    # LLM and raise ``TypeError: object MagicMock can't be used in
    # 'await' expression``.
    monkeypatch.setattr(
        bridge_mod,
        "SemanticEvaluator",
        lambda _llm: _ApprovingEvaluator(),
    )

    call_count = {"n": 0}

    async def fake_execute(_orch, _prepared, _ctx):
        call_count["n"] += 1
        return ("dummy", {"timeline": []})

    def fake_handle(_result, _meta_exec, _ctx, _meta):
        # First call fails, second succeeds.
        if call_count["n"] == 1:
            return "fix_required", "dummy"
        return "approved", "dummy"

    monkeypatch.setattr(bridge_mod, "execute_plan", fake_execute)
    monkeypatch.setattr(
        bridge_mod, "handle_execution_result", fake_handle
    )

    def fake_prepare_plan(plan_dict, *, user_input):
        _ = user_input  # unused, kept for keyword-call compatibility
        return plan_dict, None

    monkeypatch.setattr(bridge_mod, "prepare_plan", fake_prepare_plan)

    monkeypatch.setattr(
        bridge_mod, "inject_reads_before_edits", lambda p: p
    )
    monkeypatch.setattr(
        bridge_mod, "ensure_review_step", lambda p: p
    )
    monkeypatch.setattr(
        bridge_mod, "merge_meta", lambda _m, _e: None
    )

    orch = _make_orch(use_autonomous_planner=True)
    ctx = _make_ctx()
    meta: dict[str, Any] = {"timeline": []}

    status, _result = await bridge_mod.run_autonomous_iteration(
        orch, ctx, 1, meta
    )

    assert status == "return"
    assert fake_planner.revise_calls == 1
    orch.state.reset_revisions.assert_called_once()
