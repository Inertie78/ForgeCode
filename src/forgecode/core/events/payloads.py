# core/events/payloads.py

"""Payloads typés des événements de la boucle autonome.

Définit les dataclasses LoopEvent et l'enum LoopEventType.
Le bus lui-même est dans agents/orchestrator/events/bus.py.
"""
from __future__ import annotations

from dataclasses import dataclass
from enum import Enum, auto
from typing import ClassVar

from forgecode.core.agent.types import Budget, LoopResult
from forgecode.core.planning.plan import Plan


class LoopEventType(Enum):
    """Discriminant de type pour chaque événement de boucle."""

    LOOP_STARTED = auto()
    PLAN_GENERATED = auto()
    PLAN_REVISED = auto()
    STEP_STARTED = auto()
    STEP_COMPLETED = auto()
    PATCH_PROPOSED = auto()
    EVALUATION_COMPLETED = auto()
    MEMORY_REMEMBERED = auto()
    LOOP_ESCALATED = auto()
    LOOP_COMPLETED = auto()


@dataclass(frozen=True, slots=True)
class LoopEvent:
    """Base commune — le type est un ClassVar, pas un champ."""

    event_type: ClassVar[LoopEventType]


@dataclass(frozen=True, slots=True)
class LoopStarted(LoopEvent):
    event_type: ClassVar[LoopEventType] = LoopEventType.LOOP_STARTED
    objective: str
    budget: Budget


@dataclass(frozen=True, slots=True)
class PlanGenerated(LoopEvent):
    event_type: ClassVar[LoopEventType] = LoopEventType.PLAN_GENERATED
    plan: Plan
    iteration: int


@dataclass(frozen=True, slots=True)
class PlanRevised(LoopEvent):
    event_type: ClassVar[LoopEventType] = LoopEventType.PLAN_REVISED
    plan: Plan
    iteration: int
    reason: str


@dataclass(frozen=True, slots=True)
class StepStarted(LoopEvent):
    event_type: ClassVar[LoopEventType] = LoopEventType.STEP_STARTED
    step_id: int
    step_type: str
    tool: str
    description: str


@dataclass(frozen=True, slots=True)
class StepCompleted(LoopEvent):
    event_type: ClassVar[LoopEventType] = LoopEventType.STEP_COMPLETED
    step_id: int
    success: bool
    output_summary: str


@dataclass(frozen=True, slots=True)
class PatchProposed(LoopEvent):
    event_type: ClassVar[LoopEventType] = LoopEventType.PATCH_PROPOSED
    path: str
    diff_summary: str


@dataclass(frozen=True, slots=True)
class EvaluationCompleted(LoopEvent):
    event_type: ClassVar[LoopEventType] = LoopEventType.EVALUATION_COMPLETED
    satisfied: bool
    reason: str
    confidence: float


@dataclass(frozen=True, slots=True)
class MemoryRemembered(LoopEvent):
    event_type: ClassVar[LoopEventType] = LoopEventType.MEMORY_REMEMBERED
    record_id: str
    objective: str


@dataclass(frozen=True, slots=True)
class LoopEscalated(LoopEvent):
    event_type: ClassVar[LoopEventType] = LoopEventType.LOOP_ESCALATED
    reason: str
    iterations: int


@dataclass(frozen=True, slots=True)
class LoopCompleted(LoopEvent):
    event_type: ClassVar[LoopEventType] = LoopEventType.LOOP_COMPLETED
    result: LoopResult
