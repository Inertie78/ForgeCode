# tests/core/planning/test_revise.py

"""Tests for AutonomousPlanner.revise()."""

from __future__ import annotations

import json
from typing import Any

import pytest

from forgecode.core.exceptions import LLMError
from forgecode.core.planning.autonomous_planner import (
    _MAX_REVISIONS,
    AutonomousPlanner,
)
from forgecode.core.planning.plan import Plan, PlanError, PlanStep


# ----------------------------------------------------------------------
# Fixtures
# ----------------------------------------------------------------------


def _make_plan(is_complete: bool = True) -> Plan:
    """A minimal valid plan used as the input of every revise() test."""
    return Plan(
        objective="Add `--verbose` to `forgecode doctor`.",
        steps=(
            PlanStep(
                id=0,
                description="Modify the doctor command.",
                files=("src/forgecode/cli/commands/doctor.py",),
                symbols=("doctor",),
                depends_on=(),
                success_criteria="`forgecode doctor --verbose` works.",
            ),
        ),
        is_complete=is_complete,
        rationale="Single-file change.",
    )


def _plan_json(**overrides: Any) -> str:
    """A JSON string shaped like a valid planner response."""
    data: dict[str, Any] = {
        "objective": "Add `--verbose` to `forgecode doctor`.",
        "rationale": "Revision 1: corrected file path.",
        "is_complete": True,
        "steps": [
            {
                "id": 0,
                "description": "Add `--verbose` option to doctor.",
                "files": ["src/forgecode/cli/commands/doctor.py"],
                "symbols": ["doctor"],
                "depends_on": [],
                "success_criteria": "`forgecode doctor --verbose` works.",
            }
        ],
    }
    data.update(overrides)
    return json.dumps(data)


class _FakeResponse:
    def __init__(self, text: str) -> None:
        self.text = text


class _FakeLLM:
    """Minimal BaseLLM-compatible double for revise() tests."""

    def __init__(self, responses: list[str]) -> None:
        self._responses = list(responses)
        self.calls: list[dict[str, Any]] = []

    def build_request(self, system_prompt: str, messages: list) -> dict:
        return {"system_prompt": system_prompt, "messages": messages}

    async def complete(self, request: dict) -> _FakeResponse:
        self.calls.append(request)
        if not self._responses:
            raise AssertionError(
                "FakeLLM.complete() called more times than expected"
            )
        return _FakeResponse(self._responses.pop(0))


# ----------------------------------------------------------------------
# Tests
# ----------------------------------------------------------------------


@pytest.mark.asyncio
async def test_revise_returns_adjusted_plan() -> None:
    """revise() returns a validated plan built from the LLM response."""
    plan = _make_plan()
    llm = _FakeLLM([_plan_json()])
    planner = AutonomousPlanner(llm)  # type: ignore[arg-type]

    revised = await planner.revise(plan, "FileNotFoundError: bad path")

    assert isinstance(revised, Plan)
    assert revised.is_complete is True
    assert revised.objective == plan.objective
    assert len(revised.steps) == 1
    assert revised.steps[0].files == (
        "src/forgecode/cli/commands/doctor.py",
    )
    assert len(llm.calls) == 1


@pytest.mark.asyncio
async def test_revise_three_failures_marks_incomplete() -> None:
    """revision_number > _MAX_REVISIONS returns is_complete=False, no LLM."""
    plan = _make_plan()
    llm = _FakeLLM([])  # no responses: any call would raise AssertionError
    planner = AutonomousPlanner(llm)  # type: ignore[arg-type]

    revised = await planner.revise(
        plan,
        "repeated failure",
        revision_number=_MAX_REVISIONS + 1,
    )

    assert revised.is_complete is False
    assert revised.objective == plan.objective
    assert revised.steps == plan.steps
    assert "max revisions" in revised.rationale.lower()
    assert llm.calls == []  # LLM was never called


@pytest.mark.asyncio
async def test_revise_invalid_llm_response_raises_plan_error() -> None:
    """A structurally invalid LLM response raises PlanError."""
    plan = _make_plan()
    # Missing "is_complete" → plan_from_dict raises PlanError.
    llm = _FakeLLM([
        json.dumps(
            {
                "objective": plan.objective,
                "rationale": "x",
                "steps": [
                    {
                        "id": 0,
                        "description": "x",
                        "files": [],
                        "symbols": [],
                        "depends_on": [],
                        "success_criteria": "x",
                    }
                ],
            }
        )
    ])
    planner = AutonomousPlanner(llm)  # type: ignore[arg-type]

    with pytest.raises(PlanError):
        await planner.revise(plan, "boom")


@pytest.mark.asyncio
async def test_revise_non_json_response_raises_llm_error() -> None:
    """A non-JSON LLM response raises LLMError (JSON boundary)."""
    plan = _make_plan()
    llm = _FakeLLM(["not json at all"])
    planner = AutonomousPlanner(llm)  # type: ignore[arg-type]

    with pytest.raises(LLMError):
        await planner.revise(plan, "boom")


@pytest.mark.asyncio
async def test_revise_prompt_contains_plan_failure_and_number() -> None:
    """The rendered prompt embeds PLAN, FAILURE and REVISION_NUMBER."""
    plan = _make_plan()
    llm = _FakeLLM([_plan_json()])
    planner = AutonomousPlanner(llm)  # type: ignore[arg-type]

    await planner.revise(plan, "distinctive-failure-token", revision_number=2)

    assert len(llm.calls) == 1
    prompt = llm.calls[0]["messages"][0]["content"]
    assert "distinctive-failure-token" in prompt
    # The plan is serialized with its objective.
    assert plan.objective in prompt
    # REVISION_NUMBER and MAX_REVISIONS are rendered.
    assert "2" in prompt
    assert str(_MAX_REVISIONS) in prompt
