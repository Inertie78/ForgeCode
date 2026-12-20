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

def test_plan_to_dict_is_json_compatible() -> None:
    """D30-bis : plan_to_dict produit du JSON-compatible pur (pas de tuple)."""
    import json

    from forgecode.core.planning.plan import (
        Plan,
        PlanStep,
        plan_from_dict,
        plan_to_dict,
    )

    plan = Plan(
        objective="regression test for D30-bis",
        steps=(
            PlanStep(
                id=1,
                description="step one",
                files=("a.py", "b.py"),
                symbols=("func_a",),
                depends_on=(),
                success_criteria="tests pass",
            ),
            PlanStep(
                id=2,
                description="step two",
                files=("c.py",),
                symbols=(),
                depends_on=(1,),
                success_criteria="lint passes",
            ),
        ),
        is_complete=True,
        rationale="exercises files, symbols and depends_on tuples",
    )

    data = plan_to_dict(plan)
    # 1. JSON-compatible pur (pas de tuple)
    serialized = json.dumps(data)
    # 2. Round-trip lossless
    restored = plan_from_dict(json.loads(serialized))
    assert restored == plan

def test_validate_plan_rejects_unknown_step_type() -> None:
    """type invalide (ex. 'write_file') → PlanError."""
    plan = Plan(
        objective="x",
        steps=(
            PlanStep(
                id=0,
                description="a",
                type="write_file",  # invalide (c'est un tool)
                tool="write_file",
            ),
        ),
        is_complete=True,
    )
    with pytest.raises(PlanError, match="invalid type"):
        validate_plan(plan)


def test_validate_plan_accepts_edit_type() -> None:
    """type='edit' valide (avec args complets pour write_file)."""
    plan = Plan(
        objective="x",
        steps=(
            PlanStep(
                id=0,
                description="a",
                type="edit",
                tool="write_file",
                args={"path": "a.py", "content": "print(1)"},
            ),
        ),
        is_complete=True,
    )
    validate_plan(plan)


def test_validate_plan_error_message_mentions_tool_confusion() -> None:
    """Le message d'erreur explique type vs tool."""
    plan = Plan(
        objective="x",
        steps=(
            PlanStep(
                id=0,
                description="a",
                type="edit_file",  # tool, pas type
                tool="edit_file",
            ),
        ),
        is_complete=True,
    )
    with pytest.raises(PlanError) as exc_info:
        validate_plan(plan)
    msg = str(exc_info.value)
    assert "not the tool name" in msg or "NOT the tool name" in msg

def test_validate_plan_rejects_write_file_with_empty_args() -> None:
    """write_file avec args={} → PlanError."""
    plan = Plan(
        objective="x",
        steps=(
            PlanStep(
                id=0,
                description="write",
                type="edit",
                tool="write_file",
                args={},   # ← manquant
                files=("a.py",),
            ),
        ),
        is_complete=True,
    )
    with pytest.raises(PlanError, match="missing required args"):
        validate_plan(plan)


def test_validate_plan_rejects_write_file_missing_content() -> None:
    """write_file avec path seul (sans content) → PlanError."""
    plan = Plan(
        objective="x",
        steps=(
            PlanStep(
                id=0,
                description="write",
                type="edit",
                tool="write_file",
                args={"path": "a.py"},   # ← content manquant
                files=("a.py",),
            ),
        ),
        is_complete=True,
    )
    with pytest.raises(PlanError, match="missing required args"):
        validate_plan(plan)


def test_validate_plan_accepts_write_file_with_args() -> None:
    """write_file avec path + content → OK."""
    plan = Plan(
        objective="x",
        steps=(
            PlanStep(
                id=0,
                description="write",
                type="edit",
                tool="write_file",
                args={"path": "a.py", "content": "print(1)"},
                files=("a.py",),
            ),
        ),
        is_complete=True,
    )
    validate_plan(plan)  # must not raise

# ----------------------------------------------------------------------
# Repair (Bug C / Bug D)
# ----------------------------------------------------------------------


def test_repair_type_is_tool_name() -> None:
    """Bug C : type='write_file' → réparé en 'edit' par plan_from_dict."""
    from forgecode.core.planning.plan import plan_from_dict

    data = {
        "objective": "x",
        "is_complete": True,
        "rationale": "",
        "steps": [
            {
                "id": 0,
                "type": "write_file",  # Bug C : tool name in type
                "tool": "write_file",
                "args": {"path": "a.py", "content": "print(1)"},
                "description": "d",
                "files": ["a.py"],
            }
        ],
    }
    plan = plan_from_dict(data)
    assert plan.steps[0].type == "edit"


def test_repair_empty_args_write_file() -> None:
    """Bug D : args={} + files=['a.py'] → args.path='a.py'."""
    from forgecode.core.planning.plan import plan_from_dict

    data = {
        "objective": "x",
        "is_complete": True,
        "rationale": "",
        "steps": [
            {
                "id": 0,
                "type": "edit",
                "tool": "write_file",
                "args": {},  # Bug D : empty
                "description": "d",
                "files": ["a.py"],
            }
        ],
    }
    plan = plan_from_dict(data)
    assert plan.steps[0].args["path"] == "a.py"
    assert plan.steps[0].args["content"] == ""


def test_repair_does_not_touch_edit_file() -> None:
    """edit_file avec args={} n'est PAS réparé (old/new inconnus)."""
    from forgecode.core.planning.plan import plan_from_dict

    data = {
        "objective": "x",
        "is_complete": True,
        "rationale": "",
        "steps": [
            {
                "id": 0,
                "type": "edit",
                "tool": "edit_file",
                "args": {},  # non réparé
                "description": "d",
                "files": ["a.py"],
            }
        ],
    }
    with pytest.raises(PlanError, match="missing required args"):
        plan_from_dict(data)


def test_repair_type_is_unknown_tool() -> None:
    """type='foobar' (pas un tool connu) → PAS réparé, rejeté."""
    from forgecode.core.planning.plan import plan_from_dict

    data = {
        "objective": "x",
        "is_complete": True,
        "rationale": "",
        "steps": [
            {
                "id": 0,
                "type": "foobar",  # ni tool ni type valide
                "tool": "write_file",
                "args": {"path": "a.py", "content": "x"},
                "description": "d",
                "files": ["a.py"],
            }
        ],
    }
    with pytest.raises(PlanError, match="invalid type"):
        plan_from_dict(data)
