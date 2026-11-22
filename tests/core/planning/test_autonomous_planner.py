# tests/core/planning/test_autonomous_planner.py

"""Unit tests for AutonomousPlanner with a mocked LLM.

All tests use :class:`PlanningFakeLLM` — no real network call, no
real model load. The project summary is built from a tiny
synthetic workspace created in ``tmp_path``.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from forgecode.core.exceptions import LLMError
from forgecode.core.planning.autonomous_planner import AutonomousPlanner
from forgecode.core.planning.plan import MAX_PLAN_STEPS, Plan, PlanError
from forgecode.utils.prompts.manager import PromptManager

from tests.core.planning._fake_llm import PlanningFakeLLM


# ----------------------------------------------------------------------
# Fixtures
# ----------------------------------------------------------------------


@pytest.fixture()
def workspace(tmp_path: Path) -> Path:
    """A tiny Python project with two files and one internal edge."""
    pkg = tmp_path / "src" / "demo"
    pkg.mkdir(parents=True)
    (pkg / "__init__.py").write_text("", encoding="utf-8")
    (pkg / "core.py").write_text(
        "def hello() -> str:\n    return 'hi'\n",
        encoding="utf-8",
    )
    (pkg / "cli.py").write_text(
        "from .core import hello\n\n"
        "def main() -> None:\n    print(hello())\n",
        encoding="utf-8",
    )
    return tmp_path


def _make_planner(
    response: str,
) -> tuple[AutonomousPlanner, PlanningFakeLLM]:
    """Build a planner wired to a single fake LLM.

    The planner owns its own ``PromptManager`` (pointing at
    ``prompts/planning/``), so no manager needs to be injected.
    """
    fake = PlanningFakeLLM(response)
    planner = AutonomousPlanner(fake)
    return planner, fake


def _plan_json(
    *,
    objective: str = "do something",
    steps: list[dict] | None = None,
    is_complete: bool = True,
    rationale: str = "because",
) -> str:
    if steps is None:
        steps = [
            {
                "id": 0,
                "description": "step one",
                "files": [],
                "symbols": [],
                "depends_on": [],
                "success_criteria": "it works",
            }
        ]
    return json.dumps(
        {
            "objective": objective,
            "rationale": rationale,
            "is_complete": is_complete,
            "steps": steps,
        }
    )


# ----------------------------------------------------------------------
# 1. plan() returns a valid Plan
# ----------------------------------------------------------------------


@pytest.mark.asyncio
async def test_plan_returns_valid_plan(workspace: Path) -> None:
    planner, _ = _make_planner(_plan_json())
    plan = await planner.plan("do something", workspace)

    assert isinstance(plan, Plan)
    assert plan.objective == "do something"
    assert len(plan.steps) == 1
    assert plan.steps[0].id == 0
    assert plan.is_complete is True


# ----------------------------------------------------------------------
# 2. Simple objective → 1-3 steps
# ----------------------------------------------------------------------


@pytest.mark.asyncio
async def test_plan_simple_objective_few_steps(workspace: Path) -> None:
    steps = [
        {
            "id": 0,
            "description": "create the file",
            "files": [],
            "symbols": [],
            "depends_on": [],
            "success_criteria": "file exists",
        },
        {
            "id": 1,
            "description": "add a test",
            "files": [],
            "symbols": [],
            "depends_on": [0],
            "success_criteria": "pytest passes",
        },
    ]
    planner, _ = _make_planner(
        _plan_json(objective="add one function", steps=steps),
    )
    plan = await planner.plan("add one function", workspace)

    assert 1 <= len(plan.steps) <= 3


# ----------------------------------------------------------------------
# 3. Complex objective → 5-10 steps
# ----------------------------------------------------------------------


@pytest.mark.asyncio
async def test_plan_complex_objective_many_steps(workspace: Path) -> None:
    steps = [
        {
            "id": i,
            "description": f"step {i}",
            "files": [],
            "symbols": [],
            "depends_on": [i - 1] if i > 0 else [],
            "success_criteria": "ok",
        }
        for i in range(7)
    ]
    planner, _ = _make_planner(
        _plan_json(objective="big refactor", steps=steps),
    )
    plan = await planner.plan("big refactor", workspace)

    assert 5 <= len(plan.steps) <= MAX_PLAN_STEPS


# ----------------------------------------------------------------------
# 4. is_complete=False is propagated
# ----------------------------------------------------------------------


@pytest.mark.asyncio
async def test_plan_is_incomplete_propagated(workspace: Path) -> None:
    planner, _ = _make_planner(
        _plan_json(is_complete=False, rationale="ambiguous"),
    )
    plan = await planner.plan("vague goal", workspace)

    assert plan.is_complete is False
    assert "ambiguous" in plan.rationale


# ----------------------------------------------------------------------
# 5. Invalid LLM response (not JSON) → LLMError
# ----------------------------------------------------------------------


@pytest.mark.asyncio
async def test_plan_invalid_json_raises_llm_error(
    workspace: Path,
) -> None:
    planner, _ = _make_planner("this is not JSON at all")

    with pytest.raises(LLMError, match="not valid JSON"):
        await planner.plan("x", workspace)


@pytest.mark.asyncio
async def test_plan_empty_response_raises_llm_error(
    workspace: Path,
) -> None:
    planner, _ = _make_planner("")

    with pytest.raises(LLMError, match="empty"):
        await planner.plan("x", workspace)


# ----------------------------------------------------------------------
# 6. _target_files enriches/validates files against the indexer
# ----------------------------------------------------------------------


@pytest.mark.asyncio
async def test_plan_filters_unknown_files(workspace: Path) -> None:
    # The workspace has src/demo/core.py and src/demo/cli.py, and
    # cli.py imports core.py so both appear in the internal graph.
    # The LLM cites core.py (real) and ghost.py (hallucinated).
    steps = [
        {
            "id": 0,
            "description": "edit core",
            "files": ["src/demo/core.py", "src/demo/ghost.py"],
            "symbols": ["hello"],
            "depends_on": [],
            "success_criteria": "hello returns hi",
        }
    ]
    planner, _ = _make_planner(_plan_json(steps=steps))
    plan = await planner.plan("edit core", workspace)

    files = plan.steps[0].files
    assert "src/demo/core.py" in files
    assert "src/demo/ghost.py" not in files
    assert plan.is_complete is True  # one file survived


@pytest.mark.asyncio
async def test_plan_downgrades_when_all_files_unknown(
    workspace: Path,
) -> None:
    # Every step cites a file that does not exist in the project.
    steps = [
        {
            "id": 0,
            "description": "edit ghost",
            "files": ["src/ghost.py"],
            "symbols": [],
            "depends_on": [],
            "success_criteria": "n/a",
        },
        {
            "id": 1,
            "description": "edit phantom",
            "files": ["src/phantom.py"],
            "symbols": [],
            "depends_on": [0],
            "success_criteria": "n/a",
        },
    ]
    planner, _ = _make_planner(
        _plan_json(steps=steps, is_complete=True),
    )
    plan = await planner.plan("go", workspace)

    assert plan.is_complete is False
    assert all(step.files == () for step in plan.steps)


# ----------------------------------------------------------------------
# Extra robustness
# ----------------------------------------------------------------------


@pytest.mark.asyncio
async def test_plan_empty_objective_raises_plan_error(
    workspace: Path,
) -> None:
    planner, _ = _make_planner(_plan_json())

    with pytest.raises(PlanError, match="objective"):
        await planner.plan("   ", workspace)


@pytest.mark.asyncio
async def test_plan_json_array_raises_plan_error(
    workspace: Path,
) -> None:
    planner, _ = _make_planner("[1, 2, 3]")

    with pytest.raises(PlanError, match="must be a JSON object"):
        await planner.plan("x", workspace)


@pytest.mark.asyncio
async def test_plan_bad_field_type_raises_plan_error(
    workspace: Path,
) -> None:
    bad = json.dumps(
        {
            "objective": "x",
            "rationale": "r",
            "is_complete": "yes",  # not a bool
            "steps": [],
        }
    )
    planner, _ = _make_planner(bad)

    with pytest.raises(PlanError, match="is_complete"):
        await planner.plan("x", workspace)


@pytest.mark.asyncio
async def test_plan_cycle_in_steps_raises_plan_error(
    workspace: Path,
) -> None:
    steps = [
        {
            "id": 0,
            "description": "a",
            "files": [],
            "symbols": [],
            "depends_on": [1],
            "success_criteria": "n/a",
        },
        {
            "id": 1,
            "description": "b",
            "files": [],
            "symbols": [],
            "depends_on": [0],
            "success_criteria": "n/a",
        },
    ]
    planner, _ = _make_planner(_plan_json(steps=steps))

    with pytest.raises(PlanError, match="cycle"):
        await planner.plan("x", workspace)


@pytest.mark.asyncio
async def test_plan_prompt_contains_objective_and_project_summary(
    workspace: Path,
) -> None:
    planner, fake = _make_planner(_plan_json())
    await planner.plan("MY UNIQUE OBJECTIVE XYZ", workspace)

    assert len(fake.prompts) == 1
    prompt = fake.prompts[0]
    assert "MY UNIQUE OBJECTIVE XYZ" in prompt
    assert "Project Summary" in prompt or "src/demo" in prompt
    assert str(MAX_PLAN_STEPS) in prompt


@pytest.mark.asyncio
async def test_plan_missing_prompt_raises_llm_error(
    workspace: Path, tmp_path: Path
) -> None:
    # Point the planner's internal prompt manager at an empty
    # directory: load() raises FileNotFoundError → LLMError.
    empty = tmp_path / "empty_prompts"
    empty.mkdir()
    broken_pm = PromptManager(base_path=str(empty))

    planner, _ = _make_planner(_plan_json())
    planner._prompt_manager = broken_pm

    with pytest.raises(LLMError, match="missing"):
        await planner.plan("x", workspace)
