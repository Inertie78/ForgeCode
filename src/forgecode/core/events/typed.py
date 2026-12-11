# core/events/typed.py

"""Mapping LoopEventType → topic + helper d'émission typée."""
from __future__ import annotations

from typing import Protocol

from forgecode.core.events.payloads import LoopEvent, LoopEventType


TOPICS: dict[LoopEventType, str] = {
    LoopEventType.LOOP_STARTED: "loop_started",
    LoopEventType.PLAN_GENERATED: "loop_plan_generated",
    LoopEventType.PLAN_REVISED: "loop_plan_revised",
    LoopEventType.STEP_STARTED: "loop_step_started",
    LoopEventType.STEP_COMPLETED: "loop_step_completed",
    LoopEventType.PATCH_PROPOSED: "loop_patch_proposed",
    LoopEventType.EVALUATION_COMPLETED: "loop_evaluation_completed",
    LoopEventType.MEMORY_REMEMBERED: "loop_memory_remembered",
    LoopEventType.LOOP_ESCALATED: "loop_escalated",
    LoopEventType.LOOP_COMPLETED: "loop_completed",
}


class _BusWithEmitLoop(Protocol):
    """Interface minimale attendue du bus (API typée)."""
    async def emit_loop(self, event: LoopEvent) -> None: ...


async def emit_typed(event: LoopEvent, bus: _BusWithEmitLoop | None) -> None:
    """Émet un LoopEvent typé sur le bus fourni.

    No-op si `bus is None` — l'observabilité est best-effort.
    """
    if bus is None:
        return
    await bus.emit_loop(event)


__all__ = ["emit_typed", "TOPICS"]
