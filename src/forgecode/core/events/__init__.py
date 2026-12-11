# core/events/__init__.py

"""Package events — payloads typés + sérialisation + helper d'émission.

Le bus lui-même vit dans agents/orchestrator/events/bus.py (AgentEventBus).
Ce package ne contient que les types et les helpers, pas d'état global.
"""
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
from forgecode.core.events.serialization import to_dict, to_json
from forgecode.core.events.typed import TOPICS, emit_typed

__all__ = [
    "LoopEvent",
    "LoopEventType",
    "LoopStarted",
    "PlanGenerated",
    "PlanRevised",
    "StepStarted",
    "StepCompleted",
    "PatchProposed",
    "EvaluationCompleted",
    "MemoryRemembered",
    "LoopEscalated",
    "LoopCompleted",
    "to_dict",
    "to_json",
    "emit_typed",
    "TOPICS",
]
