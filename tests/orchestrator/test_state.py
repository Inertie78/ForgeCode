# tests/agents/orchestrator/test_state.py

from __future__ import annotations

import pytest

from forgecode.agents.orchestrator.state import (
    MAX_FAILURE_HISTORY,
    AutonomousState,
)


# ---------------------------------------------------------------------------
# INITIAL STATE
# ---------------------------------------------------------------------------


def test_initial_state_is_empty():
    state = AutonomousState()

    assert state.failure_history == []
    assert state.is_retry is False
    assert state.retry_count == 0


def test_get_failure_history_returns_copy():
    state = AutonomousState()
    state.record_failure("plan", "error", ["issue"])

    history = state.get_failure_history()
    history.append({"fake": True})

    # La copie ne doit pas polluer l'état interne
    assert len(state.failure_history) == 1


# ---------------------------------------------------------------------------
# record_failure
# ---------------------------------------------------------------------------


def test_record_failure_appends_entry():
    state = AutonomousState()
    state.record_failure("plan A", "boom", ["bad syntax"])

    assert len(state.failure_history) == 1

    entry = state.failure_history[0]
    assert entry["plan"] == "plan A"
    assert entry["error"] == "boom"
    assert entry["issues"] == ["bad syntax"]


def test_record_failure_truncates_plan():
    state = AutonomousState()
    long_plan = "x" * 500
    state.record_failure(long_plan, "error", [])

    # Le plan est tronqué à 200 chars
    assert len(state.failure_history[0]["plan"]) == 200


def test_record_failure_default_issues():
    state = AutonomousState()
    state.record_failure("plan", "error", [])

    assert state.failure_history[0]["issues"] == ["No specific issues"]


def test_record_failure_sets_retry_flag_and_count():
    state = AutonomousState()
    state.record_failure("plan", "error", [])

    assert state.is_retry is True
    assert state.retry_count == 1


def test_record_failure_limits_history():
    state = AutonomousState()
    for i in range(10):
        state.record_failure(f"plan{i}", f"error{i}", [])

    # Limité à MAX_FAILURE_HISTORY
    assert len(state.failure_history) == MAX_FAILURE_HISTORY
    # Garde les plus récents
    assert state.failure_history[-1]["error"] == "error9"


def test_record_failure_increments_count():
    state = AutonomousState()
    state.record_failure("plan1", "error1", [])
    state.record_failure("plan2", "error2", [])

    assert state.retry_count == 2


# ---------------------------------------------------------------------------
# record_success
# ---------------------------------------------------------------------------


def test_record_success_resets_state():
    state = AutonomousState()
    state.record_failure("plan", "error", [])
    state.record_success()

    assert state.failure_history == []
    assert state.is_retry is False
    assert state.retry_count == 0


# ---------------------------------------------------------------------------
# build_failure_context
# ---------------------------------------------------------------------------


def test_build_failure_context_empty():
    state = AutonomousState()
    assert state.build_failure_context() == ""


def test_build_failure_context_includes_attempts():
    state = AutonomousState()
    state.record_failure("plan1", "boom", ["bad syntax"])
    state.record_failure("plan2", "crash", ["missing import"])

    context = state.build_failure_context()

    assert "PREVIOUS ATTEMPTS" in context
    assert "### Attempt 1" in context
    assert "### Attempt 2" in context
    assert "boom" in context
    assert "bad syntax" in context
    assert "crash" in context


# ---------------------------------------------------------------------------
# inject_into
# ---------------------------------------------------------------------------


class FakeCtx:
    def __init__(self):
        self.data = {}


def test_inject_into_empty_ctx():
    state = AutonomousState()
    ctx = FakeCtx()

    state.inject_into(ctx)

    assert ctx.data["failure_history"] == []
    assert ctx.data["is_retry"] is False
    assert ctx.data["retry_count"] == 0


def test_inject_into_after_failure():
    state = AutonomousState()
    state.record_failure("plan", "error", [])

    ctx = FakeCtx()
    state.inject_into(ctx)

    assert len(ctx.data["failure_history"]) == 1
    assert ctx.data["is_retry"] is True
    assert ctx.data["retry_count"] == 1


def test_inject_into_creates_data_if_missing():
    """inject_into doit créer ctx.data si absent."""

    class CtxWithoutData:
        pass

    ctx = CtxWithoutData()
    state = AutonomousState()
    state.inject_into(ctx)

    # Pylance ne connaît pas l'attribut `data` ajouté dynamiquement
    assert hasattr(ctx, "data")
    assert "failure_history" in getattr(ctx, "data")
