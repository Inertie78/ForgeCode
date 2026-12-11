# core/events/serialization.py

"""Sérialisation JSON des LoopEvent (pour bus, headless, tests)."""
from __future__ import annotations

import json
from typing import Any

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


def to_dict(event: LoopEvent) -> dict[str, Any]:
    """Convertit un LoopEvent en dict JSON-sérialisable."""
    base: dict[str, Any] = {"event_type": event.event_type.name}

    if isinstance(event, LoopStarted):
        base |= {
            "objective": event.objective,
            "budget": {
                "max_iterations": event.budget.max_iterations,
                "max_seconds": event.budget.max_seconds,
                "max_tokens": event.budget.max_tokens,
            },
        }
    elif isinstance(event, PlanGenerated):
        base |= {"plan": plan_to_dict(event.plan), "iteration": event.iteration}
    elif isinstance(event, PlanRevised):
        base |= {
            "plan": plan_to_dict(event.plan),
            "iteration": event.iteration,
            "reason": event.reason,
        }
    elif isinstance(event, StepStarted):
        base |= {
            "step_id": event.step_id,
            "step_type": event.step_type,
            "tool": event.tool,
            "description": event.description,
        }
    elif isinstance(event, StepCompleted):
        base |= {
            "step_id": event.step_id,
            "success": event.success,
            "output_summary": event.output_summary,
        }
    elif isinstance(event, PatchProposed):
        base |= {"path": event.path, "diff_summary": event.diff_summary}
    elif isinstance(event, EvaluationCompleted):
        base |= {
            "satisfied": event.satisfied,
            "reason": event.reason,
            "confidence": event.confidence,
        }
    elif isinstance(event, MemoryRemembered):
        base |= {"record_id": event.record_id, "objective": event.objective}
    elif isinstance(event, LoopEscalated):
        base |= {"reason": event.reason, "iterations": event.iterations}
    elif isinstance(event, LoopCompleted):
        base |= {
            "result": {
                "objective": event.result.objective,
                "iterations": event.result.iterations,
                "final_satisfied": event.result.final_satisfied,
                "escalation_reason": event.result.escalation_reason,
            }
        }
    return base


def to_json(event: LoopEvent) -> str:
    return json.dumps(to_dict(event), ensure_ascii=False)


__all__ = ["to_dict", "to_json"]
