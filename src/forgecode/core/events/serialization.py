# core/events/serialization.py

"""Sérialisation JSON des LoopEvent (pour bus, headless, tests).

Le format produit par :func:`to_dict` est un **contrat public** : il est
consommé par le bus typé, le mode headless, et les tests. Toute
évolution du schéma doit donc être réfléchie (voir docs/CHANGELOG.md).

Pour garder ``to_dict`` simple (complexité cyclomatique basse, cf.
xenon), le dispatch se fait via un **registry** ``_SERIALIZERS``
indexé par type d'événement. Ajouter un nouvel événement = ajouter
une fonction ``_serialize_xxx`` + une entrée dans le dict.
"""
from __future__ import annotations

import json
from typing import Any, Callable

from forgecode.core.events.payloads import (
    EvaluationCompleted,
    LoopCompleted,
    LoopEscalated,
    LoopEvent,
    LoopStarted,
    MemoryRemembered,
    PatchProposed,
    PlanGenerated,
    PlanRevised,
    StepCompleted,
    StepStarted,
)
from forgecode.core.planning.plan import plan_to_dict

# Type d'un handler de sérialisation : reçoit l'événement, renvoie le
# sous-dict à fusionner dans le dict de base.
_Serializer = Callable[[Any], dict[str, Any]]


# ---------------------------------------------------------------------------
# Handlers individuels — un par type d'événement
# ---------------------------------------------------------------------------

def _serialize_loop_started(event: LoopStarted) -> dict[str, Any]:
    budget = event.budget
    return {
        "objective": event.objective,
        "budget": {
            "max_iterations": budget.max_iterations,
            "max_seconds": budget.max_seconds,
            "max_tokens": budget.max_tokens,
        },
    }


def _serialize_plan_generated(event: PlanGenerated) -> dict[str, Any]:
    return {
        "plan": plan_to_dict(event.plan),
        "iteration": event.iteration,
    }


def _serialize_plan_revised(event: PlanRevised) -> dict[str, Any]:
    return {
        "plan": plan_to_dict(event.plan),
        "iteration": event.iteration,
        "reason": event.reason,
    }


def _serialize_step_started(event: StepStarted) -> dict[str, Any]:
    return {
        "step_id": event.step_id,
        "step_type": event.step_type,
        "tool": event.tool,
        "description": event.description,
    }


def _serialize_step_completed(event: StepCompleted) -> dict[str, Any]:
    return {
        "step_id": event.step_id,
        "success": event.success,
        "output_summary": event.output_summary,
    }


def _serialize_patch_proposed(event: PatchProposed) -> dict[str, Any]:
    return {
        "path": event.path,
        "diff_summary": event.diff_summary,
    }


def _serialize_evaluation_completed(event: EvaluationCompleted) -> dict[str, Any]:
    return {
        "satisfied": event.satisfied,
        "reason": event.reason,
        "confidence": event.confidence,
    }


def _serialize_memory_remembered(event: MemoryRemembered) -> dict[str, Any]:
    return {
        "record_id": event.record_id,
        "objective": event.objective,
    }


def _serialize_loop_escalated(event: LoopEscalated) -> dict[str, Any]:
    return {
        "reason": event.reason,
        "iterations": event.iterations,
    }


def _serialize_loop_completed(event: LoopCompleted) -> dict[str, Any]:
    result = event.result
    return {
        "result": {
            "objective": result.objective,
            "iterations": result.iterations,
            "final_satisfied": result.final_satisfied,
            "escalation_reason": result.escalation_reason,
        },
    }


# ---------------------------------------------------------------------------
# Registry : type d'événement -> handler
# ---------------------------------------------------------------------------

_SERIALIZERS: dict[type[LoopEvent], _Serializer] = {
    LoopStarted: _serialize_loop_started,
    PlanGenerated: _serialize_plan_generated,
    PlanRevised: _serialize_plan_revised,
    StepStarted: _serialize_step_started,
    StepCompleted: _serialize_step_completed,
    PatchProposed: _serialize_patch_proposed,
    EvaluationCompleted: _serialize_evaluation_completed,
    MemoryRemembered: _serialize_memory_remembered,
    LoopEscalated: _serialize_loop_escalated,
    LoopCompleted: _serialize_loop_completed,
}


# ---------------------------------------------------------------------------
# API publique
# ---------------------------------------------------------------------------

def to_dict(event: LoopEvent) -> dict[str, Any]:
    """Convertit un :class:`LoopEvent` en dict JSON-sérialisable.

    Le dict contient toujours ``event_type`` (nom de l'enum) suivi des
    champs spécifiques au type d'événement. Si le type n'est pas
    enregistré, une :class:`TypeError` est levée (fail-fast : mieux
    vaut une erreur claire qu'un dict silencieusement incomplet).
    """
    serializer = _SERIALIZERS.get(type(event))
    if serializer is None:
        raise TypeError(
            f"Type d'événement non supporté par to_dict(): {type(event).__name__!r}. "
            f"Ajoutez un handler dans _SERIALIZERS."
        )
    base: dict[str, Any] = {"event_type": event.event_type.name}
    base |= serializer(event)
    return base


def to_json(event: LoopEvent) -> str:
    """Sérialise un :class:`LoopEvent` en JSON (UTF-8, non-ASCII préservé)."""
    return json.dumps(to_dict(event), ensure_ascii=False)


__all__ = ["to_dict", "to_json"]
