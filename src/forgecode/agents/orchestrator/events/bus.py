# agents/orchestrator/events/bus.py

"""AgentEventBus — bus d'événements unique de ForgeCode.

Deux APIs cohabitent :

1. **API string legacy** (utilisée par `_publish.py`, `post_handler`,
   `chat_loop`, `plan_runner`, la future TUI) :
       bus.publish_nowait(AgentEvent(kind=EventKind.PLAN_COMPLETED,
                                     agent="Executor", data={...}))
       bus.subscribe(EventKind.PLAN_COMPLETED, handler)

2. **API typée LoopEvent** (boucle autonome) :
       await bus.emit_loop(LoopStarted(objective=..., budget=...))
       bus.subscribe_loop(LoopEventType.LOOP_STARTED, handler)

L'API string est **sync** (`publish_nowait` met dans une queue) ;
l'API typée est **async** (par symétrie avec l'ancienne API).

Les deux partagent la même queue et le même dispatcher.

Cycle de vie :
    bus = AgentEventBus()      # création
    bus.start()                # démarre le dispatcher
    bus.publish_nowait(...)    # émission (sync)
    await bus.stop()           # arrêt propre
"""
from __future__ import annotations

import asyncio
import contextlib
from dataclasses import dataclass
from enum import Enum
from typing import Any, Callable, Dict, List

from forgecode.core.constants import EVENT_QUEUE_SIZE
from forgecode.core.events.payloads import LoopEvent, LoopEventType
from forgecode.core.events.serialization import to_dict
from forgecode.core.logger import LoggerManager


# ---------------------------------------------------------------------------
# EventKind — enum des topics string
# ---------------------------------------------------------------------------

class EventKind(str, Enum):
    """Topics d'événements du bus.

    Couvre :
      - les événements legacy de l'orchestrateur (`plan_started`,
        `plan_completed`, `plan_failed`, `tool_executed`, `agent_step`…)
      - les événements de la boucle autonome (`loop_started`,
        `loop_plan_generated`, …)

    Accepte dynamiquement les strings inconnus via `_missing_`, pour
    que `_publish(bus, "nouveau_topic", ...)` fonctionne sans avoir à
    modifier l'enum. C'est le contrat implicite de `_publish.py`.
    """

    # --- Legacy orchestrateur ---
    PLAN_STARTED = "plan_started"
    PLAN_COMPLETED = "plan_completed"
    PLAN_FAILED = "plan_failed"
    STEP_STARTED = "step_started"
    STEP_COMPLETED = "step_completed"
    TOOL_EXECUTED = "tool_executed"
    AGENT_STEP = "agent_step"
    LLM_REQUEST = "llm_request"
    LLM_RESPONSE = "llm_response"
    MEMORY_WRITE = "memory_write"
    PATCH_PROPOSED = "patch_proposed"
    PATCH_ACCEPTED = "patch_accepted"
    PATCH_REJECTED = "patch_rejected"

    # --- Boucle autonome (LoopEvent) ---
    LOOP_STARTED = "loop_started"
    LOOP_PLAN_GENERATED = "loop_plan_generated"
    LOOP_PLAN_REVISED = "loop_plan_revised"
    LOOP_STEP_STARTED = "loop_step_started"
    LOOP_STEP_COMPLETED = "loop_step_completed"
    LOOP_PATCH_PROPOSED = "loop_patch_proposed"
    LOOP_EVALUATION_COMPLETED = "loop_evaluation_completed"
    LOOP_MEMORY_REMEMBERED = "loop_memory_remembered"
    LOOP_ESCALATED = "loop_escalated"
    LOOP_COMPLETED = "loop_completed"

    @classmethod
    def _missing_(cls, value: object):
        """Crée dynamiquement un membre pour un string inconnu.

        Permet à `_publish(bus, "topic_futur", ...)` de fonctionner
        sans modifier l'enum. Le membre est mis en cache pour que
        `EventKind("topic_futur") is EventKind("topic_futur")`.
        """
        if not isinstance(value, str):
            return None
        new_member = str.__new__(cls, value)
        new_member._name_ = value.upper()
        new_member._value_ = value
        cls._value2member_map_[value] = new_member
        return new_member


# ---------------------------------------------------------------------------
# AgentEvent
# ---------------------------------------------------------------------------

@dataclass(frozen=True, slots=True)
class AgentEvent:
    """Enveloppe d'un événement du bus.

    Attributes:
        kind: Type de l'événement (EventKind).
        agent: Émetteur (ex: "Executor", "PatchPipeline", "AutonomousLoop").
        data: Charge utile JSON-sérialisable.
    """

    kind: EventKind
    agent: str
    data: Dict[str, Any]


# ---------------------------------------------------------------------------
# Listeners
# ---------------------------------------------------------------------------

StringListener = Callable[[AgentEvent], Any]
LoopListener = Callable[[Dict[str, Any]], Any]


# ---------------------------------------------------------------------------
# AgentEventBus
# ---------------------------------------------------------------------------

class AgentEventBus:
    """Bus pub/sub async — API string sync + API typée async."""

    def __init__(self) -> None:
        self._logger = LoggerManager.get_logger(__name__)
        self._listeners: Dict[EventKind, List[StringListener]] = {}
        self._loop_listeners: Dict[LoopEventType, List[LoopListener]] = {}
        self._queue: asyncio.Queue[AgentEvent] = asyncio.Queue(
            maxsize=EVENT_QUEUE_SIZE
        )
        self._task: asyncio.Task | None = None
        self._running: bool = False
        self._history: List[AgentEvent] = []
        self._history_max: int = 1000

    # ------------------------------------------------------------------
    # API string (sync)
    # ------------------------------------------------------------------

    def subscribe(
        self,
        kind: EventKind | str,
        listener: StringListener,
    ) -> None:
        """Abonne un listener à un topic.

        Accepte un ``EventKind`` (recommandé, typé) ou un ``str``
        (rétrocompat — converti via ``EventKind(str)``, qui crée
        dynamiquement le membre via ``_missing_`` si inconnu).

        Args:
            kind: ``EventKind`` ou string du topic.
            listener: Callable sync ou async. Reçoit un ``AgentEvent``.
        """
        if isinstance(kind, str) and not isinstance(kind, EventKind):
            kind = EventKind(kind)
        self._listeners.setdefault(kind, []).append(listener)
        self._logger.debug(
            "🔧 [AgentEventBus] Listener subscribed to '%s'.", kind.value
        )

    def publish_nowait(self, event: AgentEvent) -> None:
        """Émet un événement (sync, non-bloquant).

        Si la queue est pleine, l'événement est perdu (log warning).
        Ne raise jamais : l'émission est best-effort, comme le contrat
        de `_publish.py`.
        """
        try:
            self._queue.put_nowait(event)
        except asyncio.QueueFull:
            self._logger.warning(
                "🚨 [AgentEventBus] Queue pleine, événement %s perdu",
                event.kind.value,
            )

    async def emit(
        self,
        kind: EventKind | str,
        data: Dict[str, Any],
    ) -> None:
        """Wrapper async rétrocompat — appelle ``publish_nowait``.

        Ancienne API : ``await bus.emit("tool.executed", {...})``.
        Conservée pour ne pas casser les appelants existants
        (``chat_loop``, ``post_handler``, ``_summary_builder``…).

        Args:
            kind: ``EventKind`` ou string du topic.
            data: Charge utile.
        """
        if isinstance(kind, str) and not isinstance(kind, EventKind):
            kind = EventKind(kind)
        self.publish_nowait(
            AgentEvent(kind=kind, agent="unknown", data=data)
        )

    # ------------------------------------------------------------------
    # API typée (async)
    # ------------------------------------------------------------------

    def subscribe_loop(
        self, event_type: LoopEventType, listener: LoopListener
    ) -> None:
        """Abonne un listener typé à un LoopEventType."""
        self._loop_listeners.setdefault(event_type, []).append(listener)
        self._logger.debug(
            "🔧 [AgentEventBus] Loop listener subscribed to '%s'.",
            event_type.name,
        )

    async def emit_loop(self, event: LoopEvent) -> None:
        """Émet un LoopEvent typé (converti en AgentEvent)."""
        kind_name = _LOOP_TO_KIND_VALUE[event.event_type]
        kind = EventKind(kind_name)
        self.publish_nowait(
            AgentEvent(kind=kind, agent="AutonomousLoop", data=to_dict(event))
        )

    # ------------------------------------------------------------------
    # Compat legacy UI
    # ------------------------------------------------------------------

    def to_legacy_events(self) -> List[Dict[str, Any]]:
        """Retourne l'historique au format legacy (list[dict])."""
        return [
            {"type": ev.kind.value, "payload": ev.data}
            for ev in self._history
        ]

    # ------------------------------------------------------------------
    # Dispatcher
    # ------------------------------------------------------------------

    async def _dispatch(self, event: AgentEvent) -> None:
        # Historique
        self._history.append(event)
        if len(self._history) > self._history_max:
            self._history = self._history[-self._history_max:]

        # Listeners string
        for listener in self._listeners.get(event.kind, []):
            try:
                result = listener(event)
                if asyncio.iscoroutine(result):
                    await result
            except Exception as exc:  # noqa: BLE001
                self._logger.exception(
                    "💥 [AgentEventBus] Error in string listener for "
                    "'%s': %s", event.kind.value, exc,
                )

        # Listeners typés
        loop_type = _KIND_TO_LOOP_TYPE.get(event.kind)
        if loop_type is None:
            return
        for listener in self._loop_listeners.get(loop_type, []):
            try:
                result = listener(event.data)
                if asyncio.iscoroutine(result):
                    await result
            except Exception as exc:  # noqa: BLE001
                self._logger.exception(
                    "💥 [AgentEventBus] Error in loop listener for "
                    "'%s': %s", loop_type.name, exc,
                )

    async def _run_loop(self) -> None:
        self._logger.debug("🔧 [AgentEventBus] Dispatcher loop started.")
        while self._running:
            event = await self._queue.get()
            try:
                await self._dispatch(event)
            finally:
                self._queue.task_done()
        self._logger.debug("🔧 [AgentEventBus] Dispatcher loop stopped.")

    # ------------------------------------------------------------------
    # Cycle de vie
    # ------------------------------------------------------------------

    def start(self) -> None:
        """Démarre le dispatcher (idempotent)."""
        if self._running:
            return
        self._running = True
        self._task = asyncio.create_task(self._run_loop())

    async def stop(self) -> None:
        """Arrête le dispatcher après avoir vidé la queue (idempotent)."""
        if not self._running:
            return
        self._running = False
        if self._task:
            await self._queue.join()
            self._task.cancel()
            with contextlib.suppress(asyncio.CancelledError):
                await self._task

    # ------------------------------------------------------------------
    # Introspection
    # ------------------------------------------------------------------

    @property
    def running(self) -> bool:
        return self._running

    @property
    def pending(self) -> int:
        return self._queue.qsize()


# ---------------------------------------------------------------------------
# Mapping LoopEventType ↔ EventKind
# ---------------------------------------------------------------------------

_LOOP_TO_KIND_VALUE: Dict[LoopEventType, str] = {
    LoopEventType.LOOP_STARTED: EventKind.LOOP_STARTED.value,
    LoopEventType.PLAN_GENERATED: EventKind.LOOP_PLAN_GENERATED.value,
    LoopEventType.PLAN_REVISED: EventKind.LOOP_PLAN_REVISED.value,
    LoopEventType.STEP_STARTED: EventKind.LOOP_STEP_STARTED.value,
    LoopEventType.STEP_COMPLETED: EventKind.LOOP_STEP_COMPLETED.value,
    LoopEventType.PATCH_PROPOSED: EventKind.LOOP_PATCH_PROPOSED.value,
    LoopEventType.EVALUATION_COMPLETED: EventKind.LOOP_EVALUATION_COMPLETED.value,
    LoopEventType.MEMORY_REMEMBERED: EventKind.LOOP_MEMORY_REMEMBERED.value,
    LoopEventType.LOOP_ESCALATED: EventKind.LOOP_ESCALATED.value,
    LoopEventType.LOOP_COMPLETED: EventKind.LOOP_COMPLETED.value,
}

_KIND_TO_LOOP_TYPE: Dict[EventKind, LoopEventType] = {
    EventKind(loop_kind_value): loop_type
    for loop_type, loop_kind_value in _LOOP_TO_KIND_VALUE.items()
}


__all__ = [
    "AgentEventBus",
    "AgentEvent",
    "EventKind",
    "StringListener",
    "LoopListener",
]
