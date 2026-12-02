# tests/core/planning/test_autonomous_planner_recall.py

"""Tests D34.2-05 : injection ``SIMILAR_PLANS`` dans AutonomousPlanner."""

from __future__ import annotations

from typing import Any, Callable
from unittest.mock import patch

import pytest

from forgecode.core.planning.autonomous_planner import AutonomousPlanner
from forgecode.core.planning.plan import Plan, PlanStep
from forgecode.memory.plan_record import PlanRecord, now_utc_iso


# ----------------------------------------------------------------------
# Fakes
# ----------------------------------------------------------------------


class FakeLLM:
    def __init__(self) -> None:
        self.last_request: Any = None

    def build_request(self, prompt: str, **kwargs: Any) -> Any:
        self.last_request = prompt
        return prompt

    async def complete(self, request: Any) -> Any:
        class _Response:
            text = (
                '{"objective": "x", "rationale": "r", '
                '"is_complete": false, "steps": []}'
            )
        return _Response()


class FakeProceduralMemory:
    def __init__(self, records: list[PlanRecord]) -> None:
        self.records = records
        self.calls: list[tuple[str, int]] = []

    async def recall(self, objective: str, k: int = 3) -> list[PlanRecord]:
        self.calls.append((objective, k))
        return self.records[:k]


def _make_record(
    objective: str = "past obj", outcome: str = "success"
) -> PlanRecord:
    plan = Plan(
        objective=objective,
        steps=(
            PlanStep(
                id=1,
                description="write test",
                files=("tests/test_foo.py",),
            ),
        ),
        is_complete=True,
    )
    return PlanRecord(
        objective=objective,
        plan=plan,
        files_touched=("tests/test_foo.py",),
        outcome=outcome,  # type: ignore[arg-type]
        project_fingerprint="a1b2c3d4e5f60718",
        timestamp=now_utc_iso(),
        failure_reason="" if outcome == "success" else "why",
    )


# ----------------------------------------------------------------------
# Fixture pour éviter les `# type: ignore` Pylance sur les fakes
# ----------------------------------------------------------------------


@pytest.fixture
def make_planner() -> Callable[..., AutonomousPlanner]:
    """Instancie ``AutonomousPlanner`` avec des fakes (pas BaseLLM).

    Pylance voit ``FakeLLM`` ≠ ``BaseLLM`` ; on confine le ``Any``
    ici plutôt que de saupoudrer ``# type: ignore`` dans les tests.
    """

    def _make(
        llm: Any, *, memory: Any = None, recall_k: int = 3
    ) -> AutonomousPlanner:
        return AutonomousPlanner(llm, memory=memory, recall_k=recall_k)

    return _make


# ----------------------------------------------------------------------
# Tests
# ----------------------------------------------------------------------


@pytest.mark.asyncio
async def test_no_memory_no_similar_plans_section(make_planner) -> None:
    """D34.2-05 : ``memory=None`` → pas de section (rétrocompat 34.1)."""
    planner = make_planner(FakeLLM())
    block = await planner._build_similar_plans_block("obj")
    assert block == ""


@pytest.mark.asyncio
async def test_memory_injects_similar_plans_section(make_planner) -> None:
    """D34.2-05 : records → section avec en-tête + entrées."""
    fake_mem = FakeProceduralMemory([_make_record("a"), _make_record("b")])
    planner = make_planner(FakeLLM(), memory=fake_mem)
    block = await planner._build_similar_plans_block("obj")
    assert "**SIMILAR PLANS**" in block
    assert '"a"' in block
    assert '"b"' in block


@pytest.mark.asyncio
async def test_recall_k_passed_through(make_planner) -> None:
    """D34.2-05 : ``recall_k`` propagé à ``recall``."""
    fake_mem = FakeProceduralMemory([_make_record()])
    planner = make_planner(FakeLLM(), memory=fake_mem, recall_k=5)
    await planner._build_similar_plans_block("obj")
    assert fake_mem.calls == [("obj", 5)]


@pytest.mark.asyncio
async def test_recall_k_zero_skips_recall(make_planner) -> None:
    """D34.2-05 : ``recall_k=0`` → ``recall`` non appelé."""
    fake_mem = FakeProceduralMemory([_make_record()])
    planner = make_planner(FakeLLM(), memory=fake_mem, recall_k=0)
    block = await planner._build_similar_plans_block("obj")
    assert block == ""
    assert fake_mem.calls == []


@pytest.mark.asyncio
async def test_recall_failure_degrades_to_empty(make_planner) -> None:
    """D34.2-05 : ``recall`` lève → warning + bloc vide."""
    from forgecode.core.planning import autonomous_planner as ap_mod

    class BrokenMemory:
        async def recall(self, objective: str, k: int = 3) -> list[PlanRecord]:
            raise RuntimeError("boom")

    with patch.object(ap_mod.logger, "warning") as warn_mock:
        planner = make_planner(FakeLLM(), memory=BrokenMemory())
        block = await planner._build_similar_plans_block("obj")
    assert block == ""
    warn_mock.assert_called_once()
    assert "procedural recall failed" in str(warn_mock.call_args)


def test_recall_k_negative_rejected(make_planner) -> None:
    """D34.2-03 : ``recall_k < 0`` → ValueError."""
    with pytest.raises(ValueError, match="recall_k"):
        make_planner(FakeLLM(), recall_k=-1)

def test_autonomous_plan_template_has_similar_plans_placeholder() -> None:
    """D34.2-01 : le template contient le placeholder."""
    from forgecode.prompts import get_prompt_path
    template = (
        get_prompt_path("planning") / "AUTONOMOUS_PLAN.md"
    ).read_text(encoding="utf-8")
    assert "{{SIMILAR_PLANS_BLOCK}}" in template
