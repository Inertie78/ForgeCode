# tests/chat/tui/test_consumer.py

"""Tests du LoopConsumer (branchement bus → TUI)."""
from __future__ import annotations

from tests.chat.tui._fakes import FakeBus, FakeTUI
from forgecode.chat.tui.events.consumer import LoopConsumer
from forgecode.core.agent.types import Budget, LoopResult
from forgecode.core.events import (
    EvaluationCompleted,
    LoopCompleted,
    LoopEscalated,
    LoopStarted,
    MemoryRemembered,
    PatchProposed,
    PlanGenerated,
    StepCompleted,
    StepStarted,
)

from forgecode.core.planning.plan import Plan, PlanStep


def _make_plan() -> Plan:
    return Plan(
        objective="test",
        steps=(
            PlanStep(
                id=0, description="do",
                files=(), symbols=(),
                success_criteria="done",
                type="edit", tool="write_file",
                args={"path": "a.py", "content": "print(1)"},
            ),
        ),
        is_complete=True,
        rationale="one-step",
    )


def _make_result(sat: bool = True) -> LoopResult:
    return LoopResult(
        objective="test",
        iterations=1,
        final_satisfied=sat,
        plan_history=(),
        evaluation_history=(),
        escalation_reason="" if sat else "max_iterations",
    )


def test_consumer_loop_started(fake_tui: FakeTUI):
    consumer = LoopConsumer(fake_tui)
    bus = FakeBus()
    consumer.subscribe(bus)

    bus.emit(LoopStarted(objective="test", budget=Budget()))

    assert fake_tui.state.running is True
    assert fake_tui.state.run_started_at > 0
    text = fake_tui.rendered_text()
    assert "run démarré" in text
    assert "test" in text


def test_consumer_plan_generated(fake_tui: FakeTUI):
    consumer = LoopConsumer(fake_tui)
    bus = FakeBus()
    consumer.subscribe(bus)

    plan = _make_plan()
    bus.emit(PlanGenerated(plan=plan, iteration=1))

    text = fake_tui.rendered_text()
    assert "PLAN" in text
    assert "test" in text


def test_consumer_step_started(fake_tui: FakeTUI):
    consumer = LoopConsumer(fake_tui)
    bus = FakeBus()
    consumer.subscribe(bus)

    bus.emit(StepStarted(
        step_id=0, step_type="edit", tool="write_file", description="do",
    ))

    text = fake_tui.rendered_text()
    assert "STEP 1" in text
    assert "write_file" in text


def test_consumer_step_completed(fake_tui: FakeTUI):
    consumer = LoopConsumer(fake_tui)
    bus = FakeBus()
    consumer.subscribe(bus)

    bus.emit(StepCompleted(step_id=0, success=True, output_summary="ok"))
    text = fake_tui.rendered_text()
    assert "STEP 1" in text
    assert "ok" in text


def test_consumer_patch_proposed(fake_tui: FakeTUI):
    consumer = LoopConsumer(fake_tui)
    bus = FakeBus()
    consumer.subscribe(bus)

    bus.emit(PatchProposed(path="foo.txt", diff_summary="+ hello"))
    text = fake_tui.rendered_text()
    assert "PATCH" in text
    assert "foo.txt" in text


def test_consumer_evaluation(fake_tui: FakeTUI):
    consumer = LoopConsumer(fake_tui)
    bus = FakeBus()
    consumer.subscribe(bus)

    bus.emit(EvaluationCompleted(
        satisfied=True, reason="ok", confidence=0.9,
    ))
    text = fake_tui.rendered_text()
    assert "SATISFAIT" in text


def test_consumer_memory(fake_tui: FakeTUI):
    consumer = LoopConsumer(fake_tui)
    bus = FakeBus()
    consumer.subscribe(bus)

    bus.emit(MemoryRemembered(record_id="rec_abc", objective="test"))
    text = fake_tui.rendered_text()
    assert "rec_abc" in text


def test_consumer_escalated_sets_running_false(fake_tui: FakeTUI):
    consumer = LoopConsumer(fake_tui)
    bus = FakeBus()
    consumer.subscribe(bus)

    fake_tui.state.running = True
    bus.emit(LoopEscalated(reason="max_iterations", iterations=10))

    assert fake_tui.state.running is False
    text = fake_tui.rendered_text()
    assert "ESCALADE" in text


def test_consumer_completed_sets_running_false(fake_tui: FakeTUI):
    consumer = LoopConsumer(fake_tui)
    bus = FakeBus()
    consumer.subscribe(bus)

    fake_tui.state.running = True
    bus.emit(LoopCompleted(result=_make_result(sat=True)))

    assert fake_tui.state.running is False
    assert fake_tui.state.budget_used == 1
    text = fake_tui.rendered_text()
    assert "RUN TERMINÉ" in text
