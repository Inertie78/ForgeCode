# tests/core/events/test_serialization.py

"""Tests du contrat de sérialisation JSON des LoopEvent.

Le format produit par :func:`to_dict` est un **contrat public** : il est
consommé par le bus typé, le mode headless, et les tests TUI. Toute
évolution doit être réfléchie (voir docs/CHANGELOG.md).

Ces tests sont volontairement "golden" : ils comparent le dict produit à
un dict attendu, champ par champ. Si un champ est ajouté, renommé ou
retiré, ces tests cassent — c'est voulu.
"""
from __future__ import annotations

import json

import pytest

from forgecode.core.events.payloads import (
    EvaluationCompleted,
    LoopCompleted,
    LoopEscalated,
    LoopEvent,
    LoopEventType,
    LoopStarted,
    MemoryRemembered,
    PatchProposed,
    PlanGenerated,
    PlanRevised,
    StepCompleted,
    StepStarted,
)
from forgecode.core.events.serialization import (
    _SERIALIZERS,
    to_dict,
    to_json,
)


# ---------------------------------------------------------------------------
# Fixtures : un exemplaire déterministe de chaque événement
# ---------------------------------------------------------------------------
#
# On utilise des valeurs « signature » (strings uniques, ints distincts)
# pour qu'une confusion entre deux champs soit détectée par les tests.
#
# IMPORTANT : les fixtures Plan* utilisent steps=() (tuple vide) car le
# contenu exact des steps n'est pas testé par to_dict (c'est le contrat
# de plan_to_dict, testé séparément). On évite ainsi de dépendre du
# constructeur de PlanStep dans ce fichier.
# ---------------------------------------------------------------------------

@pytest.fixture
def loop_started() -> LoopStarted:
    from forgecode.core.agent.types import Budget

    return LoopStarted(
        objective="objective-A",
        budget=Budget(max_iterations=7, max_seconds=42, max_tokens=1337),
    )


@pytest.fixture
def plan_generated() -> PlanGenerated:
    from forgecode.core.planning.plan import Plan

    return PlanGenerated(
        plan=Plan(
            objective="plan-objective-A",
            steps=(),
            is_complete=False,
        ),
        iteration=3,
    )


@pytest.fixture
def plan_revised() -> PlanRevised:
    from forgecode.core.planning.plan import Plan

    return PlanRevised(
        plan=Plan(
            objective="plan-objective-B",
            steps=(),
            is_complete=False,
        ),
        iteration=4,
        reason="reason-B",
    )


@pytest.fixture
def step_started() -> StepStarted:
    return StepStarted(
        step_id=11,
        step_type="edit",
        tool="apply_patch",
        description="description-C",
    )


@pytest.fixture
def step_completed() -> StepCompleted:
    return StepCompleted(
        step_id=12,
        success=True,
        output_summary="summary-D",
    )


@pytest.fixture
def patch_proposed() -> PatchProposed:
    return PatchProposed(
        path="src/foo.py",
        diff_summary="diff-E",
    )


@pytest.fixture
def evaluation_completed() -> EvaluationCompleted:
    return EvaluationCompleted(
        satisfied=True,
        reason="reason-F",
        confidence=0.87,
    )


@pytest.fixture
def memory_remembered() -> MemoryRemembered:
    return MemoryRemembered(
        record_id="rec-G",
        objective="objective-G",
    )


@pytest.fixture
def loop_escalated() -> LoopEscalated:
    return LoopEscalated(
        reason="reason-H",
        iterations=9,
    )


@pytest.fixture
def loop_completed() -> LoopCompleted:
    from forgecode.core.agent.types import LoopResult

    return LoopCompleted(
        result=LoopResult(
            objective="objective-I",
            iterations=5,
            final_satisfied=True,
            # escalation_reason: str = "" (défaut, pas besoin de le passer)
        ),
    )


# ---------------------------------------------------------------------------
# Tests par type : champs + golden dict
# ---------------------------------------------------------------------------

class TestLoopStarted:
    def test_event_type(self, loop_started):
        assert to_dict(loop_started)["event_type"] == "LOOP_STARTED"

    def test_objective(self, loop_started):
        assert to_dict(loop_started)["objective"] == "objective-A"

    def test_budget_full(self, loop_started):
        assert to_dict(loop_started)["budget"] == {
            "max_iterations": 7,
            "max_seconds": 42,
            "max_tokens": 1337,
        }

    def test_golden(self, loop_started):
        assert to_dict(loop_started) == {
            "event_type": "LOOP_STARTED",
            "objective": "objective-A",
            "budget": {
                "max_iterations": 7,
                "max_seconds": 42,
                "max_tokens": 1337,
            },
        }


class TestPlanGenerated:
    def test_golden_keys(self, plan_generated):
        d = to_dict(plan_generated)
        assert d["event_type"] == "PLAN_GENERATED"
        assert d["iteration"] == 3
        assert "plan" in d
        assert isinstance(d["plan"], dict)


class TestPlanRevised:
    def test_golden_keys(self, plan_revised):
        d = to_dict(plan_revised)
        assert d["event_type"] == "PLAN_REVISED"
        assert d["iteration"] == 4
        assert d["reason"] == "reason-B"
        assert isinstance(d["plan"], dict)


class TestStepStarted:
    def test_golden(self, step_started):
        assert to_dict(step_started) == {
            "event_type": "STEP_STARTED",
            "step_id": 11,
            "step_type": "edit",
            "tool": "apply_patch",
            "description": "description-C",
        }


class TestStepCompleted:
    def test_golden(self, step_completed):
        assert to_dict(step_completed) == {
            "event_type": "STEP_COMPLETED",
            "step_id": 12,
            "success": True,
            "output_summary": "summary-D",
        }

    def test_failure_kept_in_dict(self):
        ev = StepCompleted(step_id=99, success=False, output_summary="ko")
        assert to_dict(ev)["success"] is False


class TestPatchProposed:
    def test_golden(self, patch_proposed):
        assert to_dict(patch_proposed) == {
            "event_type": "PATCH_PROPOSED",
            "path": "src/foo.py",
            "diff_summary": "diff-E",
        }


class TestEvaluationCompleted:
    def test_golden(self, evaluation_completed):
        assert to_dict(evaluation_completed) == {
            "event_type": "EVALUATION_COMPLETED",
            "satisfied": True,
            "reason": "reason-F",
            "confidence": 0.87,
        }


class TestMemoryRemembered:
    def test_golden(self, memory_remembered):
        assert to_dict(memory_remembered) == {
            "event_type": "MEMORY_REMEMBERED",
            "record_id": "rec-G",
            "objective": "objective-G",
        }


class TestLoopEscalated:
    def test_golden(self, loop_escalated):
        assert to_dict(loop_escalated) == {
            "event_type": "LOOP_ESCALATED",
            "reason": "reason-H",
            "iterations": 9,
        }


class TestLoopCompleted:
    def test_golden(self, loop_completed):
        assert to_dict(loop_completed) == {
            "event_type": "LOOP_COMPLETED",
            "result": {
                "objective": "objective-I",
                "iterations": 5,
                "final_satisfied": True,
                "escalation_reason": "",
            },
        }


# ---------------------------------------------------------------------------
# Tests transverses : contrat global
# ---------------------------------------------------------------------------

class TestContract:
    def test_every_event_type_has_serializer(self):
        """Chaque valeur de LoopEventType doit avoir un serializer enregistré."""
        registered_types = {
            cls.event_type for cls in _SERIALIZERS if hasattr(cls, "event_type")
        }
        all_types = set(LoopEventType)
        missing = all_types - registered_types
        assert not missing, (
            f"Types LoopEventType sans serializer enregistré dans _SERIALIZERS : "
            f"{sorted(t.name for t in missing)}"
        )

    def test_unknown_type_raises_type_error(self):
        """Un type non enregistré lève TypeError (fail-fast)."""

        class _Unknown(LoopEvent):
            event_type = None  # type: ignore[assignment]

        with pytest.raises(TypeError, match="non supporté"):
            to_dict(_Unknown())

    def test_to_json_is_valid_json(self, loop_started):
        s = to_json(loop_started)
        assert json.loads(s) == to_dict(loop_started)

    def test_to_json_preserves_unicode(self):
        """ensure_ascii=False : les accents ne sont pas échappés en \\uXXXX."""
        from forgecode.core.agent.types import Budget

        ev = LoopStarted(
            objective="éàüñ",
            budget=Budget(max_iterations=1, max_seconds=2, max_tokens=3),
        )
        s = to_json(ev)
        assert "éàüñ" in s
        assert "\\u" not in s

    def test_to_dict_does_not_mutate_event(self, loop_started):
        """to_dict ne doit pas modifier l'événement (dataclass frozen)."""
        snapshot = (
            loop_started.objective,
            loop_started.budget.max_iterations,
            loop_started.budget.max_seconds,
            loop_started.budget.max_tokens,
        )
        to_dict(loop_started)
        after = (
            loop_started.objective,
            loop_started.budget.max_iterations,
            loop_started.budget.max_seconds,
            loop_started.budget.max_tokens,
        )
        assert snapshot == after
