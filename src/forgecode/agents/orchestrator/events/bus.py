# agents/orchestrator/events/bus.py

"""
AgentEventBus — bus d'événements asynchrone pour l'orchestrateur.

Découple les producteurs (Planner, Executor, Reviewer) des consommateurs
(UI, logs, télémétrie). Thread-safe, backpressure-aware, replayable.

Design :
    - Queue bornée (drop oldest si consumer lent) → jamais bloquer l'executor.
    - Handlers async, exécutés séquentiellement pour garantir l'ordre.
    - Historique conservé (deque borné) pour replay UI.
    - Aucune exception d'un handler ne doit casser le bus.
    - Adaptateur `to_legacy_events()` pour compatibilité UI existante.
"""

from __future__ import annotations

import asyncio
import logging
from collections import deque
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Any, Callable, Deque, Dict, List, Optional

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# EVENT MODEL
# ---------------------------------------------------------------------------

class EventKind(str, Enum):
    """Types d'événements émis par l'orchestrateur."""
    PLAN_STARTED = "plan_started"
    PLAN_COMPLETED = "plan_completed"
    PLAN_FAILED = "plan_failed"
    STEP_STARTED = "step_started"
    STEP_COMPLETED = "step_completed"
    STEP_FAILED = "step_failed"
    REVIEW_STARTED = "review_started"
    REVIEW_COMPLETED = "review_completed"
    REVIEW_REJECTED = "review_rejected"
    TEST_FAILED = "test_failed"
    PATCH_GENERATED = "patch_generated"
    PATCH_APPLIED = "patch_applied"
    ROLLBACK = "rollback"


@dataclass(frozen=True)
class AgentEvent:
    """Événement immutable émis par le bus."""
    kind: EventKind
    agent: str
    data: Dict[str, Any] = field(default_factory=dict)
    timestamp: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    sequence: int = 0

    def to_legacy_dict(self) -> Dict[str, Any]:
        """Adaptateur pour l'UI existante (ShortTermMemory format)."""
        return {
            "agent": self.agent,
            "kind": self.kind.value,
            "data": {**self.data, "timestamp": self.timestamp.isoformat()},
        }


EventHandler = Callable[[AgentEvent], Any]


# ---------------------------------------------------------------------------
# BUS
# ---------------------------------------------------------------------------

class AgentEventBus:
    """
    Bus d'événements thread-safe avec backpressure et replay.

    Args:
        history_size: nombre max d'events conservés pour replay.
        queue_size: nombre max d'events en vol (drop oldest si plein).
    """

    def __init__(self, history_size: int = 1000, queue_size: int = 256) -> None:
        if history_size <= 0 or queue_size <= 0:
            raise ValueError("history_size and queue_size must be > 0")

        self._history: Deque[AgentEvent] = deque(maxlen=history_size)
        self._handlers: List[EventHandler] = []
        self._queue: asyncio.Queue[AgentEvent] = asyncio.Queue(maxsize=queue_size)
        self._sequence = 0
        self._lock = asyncio.Lock()
        self._consumer_task: Optional[asyncio.Task] = None
        self._running = False

        # Métriques
        self._published_count = 0
        self._dropped_count = 0
        self._handler_errors = 0

    # ------------------------------------------------------------------
    # API PUBLIQUE
    # ------------------------------------------------------------------

    async def publish(self, event: AgentEvent) -> None:
        """Publie un event. Non-bloquant (drop-oldest si plein)."""
        async with self._lock:
            self._sequence += 1
            seq = self._sequence

        event = AgentEvent(
            kind=event.kind,
            agent=event.agent,
            data=event.data,
            timestamp=event.timestamp,
            sequence=seq,
        )

        self._history.append(event)

        try:
            self._queue.put_nowait(event)
        except asyncio.QueueFull:
            try:
                dropped = self._queue.get_nowait()
                self._dropped_count += 1
                logger.warning(
                    "AgentEventBus: dropped seq=%d (queue full)",
                    dropped.sequence,
                )
                self._queue.put_nowait(event)
            except Exception as exc:  # noqa: BLE001
                logger.error("AgentEventBus: enqueue failed: %s", exc)
                self._dropped_count += 1

        self._published_count += 1

    def publish_nowait(self, event: AgentEvent) -> None:
        """
        Publie sans await : schedule la coroutine sur le loop courant.

        Utilisé par les producteurs synchrones (logger.py) qui ne peuvent
        pas await. Ne lève jamais d'exception.
        """
        try:
            loop = asyncio.get_running_loop()
            loop.create_task(self.publish(event))
        except RuntimeError:
            logger.debug("AgentEventBus: no running loop, dropping event")

    def subscribe(self, handler: EventHandler) -> None:
        """Enregistre un handler. Idempotent."""
        if handler not in self._handlers:
            self._handlers.append(handler)

    def unsubscribe(self, handler: EventHandler) -> None:
        """Retire un handler. Idempotent."""
        if handler in self._handlers:
            self._handlers.remove(handler)

    def history(self) -> List[AgentEvent]:
        """Retourne une copie de l'historique (replay)."""
        return list(self._history)

    def to_legacy_events(self) -> List[Dict[str, Any]]:
        """Adaptateur pour l'UI existante (ShortTermMemory format)."""
        return [ev.to_legacy_dict() for ev in self._history]

    def metrics(self) -> Dict[str, int]:
        """Métriques d'observabilité."""
        return {
            "published": self._published_count,
            "dropped": self._dropped_count,
            "handler_errors": self._handler_errors,
            "history_size": len(self._history),
            "queue_size": self._queue.qsize(),
            "handlers": len(self._handlers),
        }

    # ------------------------------------------------------------------
    # CYCLE DE VIE
    # ------------------------------------------------------------------

    async def start(self) -> None:
        """Démarre la boucle de dispatch. Idempotent."""
        if self._running:
            return
        self._running = True
        self._consumer_task = asyncio.create_task(self._consume_loop())

    async def stop(self) -> None:
        """Arrête la boucle. Idempotent, non-bloquant."""
        if not self._running:
            return
        self._running = False
        if self._consumer_task is not None:
            try:
                await asyncio.wait_for(self._consumer_task, timeout=2.0)
            except asyncio.TimeoutError:
                self._consumer_task.cancel()
            finally:
                self._consumer_task = None

    async def __aenter__(self) -> "AgentEventBus":
        await self.start()
        return self

    async def __aexit__(self, exc_type, exc, tb) -> None:
        await self.stop()

    # ------------------------------------------------------------------
    # INTERNE
    # ------------------------------------------------------------------

    async def _consume_loop(self) -> None:
        """Boucle de dispatch : enqueue → handlers."""
        while self._running:
            try:
                event = await asyncio.wait_for(self._queue.get(), timeout=0.5)
            except asyncio.TimeoutError:
                continue
            except asyncio.CancelledError:
                break

            for handler in list(self._handlers):
                try:
                    result = handler(event)
                    if asyncio.iscoroutine(result):
                        await result
                except Exception as exc:  # noqa: BLE001
                    self._handler_errors += 1
                    logger.exception(
                        "AgentEventBus: handler %r failed on %s: %s",
                        handler, event.kind, exc,
                    )

    async def drain(self, timeout: float = 1.0) -> None:
        """Attend que la queue soit vide. Pour les tests."""
        deadline = asyncio.get_event_loop().time() + timeout
        while not self._queue.empty():
            if asyncio.get_event_loop().time() > deadline:
                raise TimeoutError("AgentEventBus.drain timeout")
            await asyncio.sleep(0.01)
