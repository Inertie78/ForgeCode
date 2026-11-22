# tests/core/planning/test_plan.py

"""Unit tests for Plan, PlanStep and validate_plan."""

from __future__ import annotations

import pytest

from forgecode.core.planning.plan import (
    MAX_PLAN_STEPS,
    Plan,
    PlanError,
    PlanStep,
    validate_plan,
)


# ----------------------------------------------------------------------
# Happy path
# ----------------------------------------------------------------------


def test_plan_step_is_frozen() -> None:
    step = PlanStep(id=0, description="do it")
    with pytest.raises(Exception):
        step.id = 1  # type: ignore[misc]


def test_plan_is_frozen() -> None:
    plan = Plan(objective="x", steps=(PlanStep(id=0, description="d"),), is_complete=True)
    with pytest.raises(Exception):
        plan.objective = "y"  # type: ignore[misc]


def test_validate_plan_accepts_minimal_plan() -> None:
    plan = Plan(
        objective="add a command",
        steps=(PlanStep(id=0, description="create file"),),
        is_complete=True,
    )
    validate_plan(plan)  # must not raise


def test_validate_plan_accepts_diamond_dependencies() -> None:
    # 0 -> 1, 0 -> 2, 1 -> 3, 2 -> 3  (a diamond, not a cycle)
    plan = Plan(
        objective="diamond",
        steps=(
            PlanStep(id=0, description="a"),
            PlanStep(id=1, description="b", depends_on=(0,)),
            PlanStep(id=2, description="c", depends_on=(0,)),
            PlanStep(id=3, description="d", depends_on=(1, 2)),
        ),
        is_complete=True,
    )
    validate_plan(plan)


# ----------------------------------------------------------------------
# Rejections
# ----------------------------------------------------------------------


def test_validate_plan_rejects_empty_objective() -> None:
    plan = Plan(
        objective="",
        steps=(PlanStep(id=0, description="x"),),
        is_complete=True,
    )
    with pytest.raises(PlanError, match="objective"):
        validate_plan(plan)


def test_validate_plan_rejects_empty_steps() -> None:
    plan = Plan(objective="x", steps=(), is_complete=True)
    with pytest.raises(PlanError, match="at least one step"):
        validate_plan(plan)


def test_validate_plan_rejects_too_many_steps() -> None:
    steps = tuple(
        PlanStep(id=i, description=f"step {i}")
        for i in range(MAX_PLAN_STEPS + 1)
    )
    plan = Plan(objective="x", steps=steps, is_complete=True)
    with pytest.raises(PlanError, match="max is"):
        validate_plan(plan)


def test_validate_plan_rejects_duplicate_ids() -> None:
    plan = Plan(
        objective="x",
        steps=(
            PlanStep(id=0, description="a"),
            PlanStep(id=0, description="b"),
        ),
        is_complete=True,
    )
    with pytest.raises(PlanError, match="duplicate"):
        validate_plan(plan)


def test_validate_plan_rejects_unknown_depends_on() -> None:
    plan = Plan(
        objective="x",
        steps=(PlanStep(id=0, description="a", depends_on=(99,)),),
        is_complete=True,
    )
    with pytest.raises(PlanError, match="unknown step id"):
        validate_plan(plan)


def test_validate_plan_rejects_self_dependency() -> None:
    plan = Plan(
        objective="x",
        steps=(PlanStep(id=0, description="a", depends_on=(0,)),),
        is_complete=True,
    )
    with pytest.raises(PlanError, match="depends on itself"):
        validate_plan(plan)


def test_validate_plan_rejects_direct_cycle() -> None:
    # 0 -> 1 -> 0
    plan = Plan(
        objective="x",
        steps=(
            PlanStep(id=0, description="a", depends_on=(1,)),
            PlanStep(id=1, description="b", depends_on=(0,)),
        ),
        is_complete=True,
    )
    with pytest.raises(PlanError, match="cycle"):
        validate_plan(plan)


def test_validate_plan_rejects_indirect_cycle() -> None:
    # 0 -> 1 -> 2 -> 0
    plan = Plan(
        objective="x",
        steps=(
            PlanStep(id=0, description="a", depends_on=(2,)),
            PlanStep(id=1, description="b", depends_on=(0,)),
            PlanStep(id=2, description="c", depends_on=(1,)),
        ),
        is_complete=True,
    )
    with pytest.raises(PlanError, match="cycle"):
        validate_plan(plan)
