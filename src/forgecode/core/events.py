# core/events.py

from __future__ import annotations

import asyncio
import contextlib
from dataclasses import dataclass
from typing import Any, Dict, List, Protocol

from .constants import EVENT_QUEUE_SIZE
from .logger import LoggerManager


@dataclass
class Event:
    """
    Base event structure for the internal EventBus.

    Attributes:
        type: Event type identifier (e.g. "tool.executed", "agent.step", "llm.request").
        payload: Arbitrary event data.
    """

    type: str
    payload: Dict[str, Any]


class EventListener(Protocol):
    """Protocol for async event listeners."""

    async def __call__(self, event: Event) -> None: ...


class EventBus:
    """
    Async event bus (pub/sub) for ForgeCode.

    - Agents, tools, plugins, and core systems can emit events.
    - Listeners can subscribe to specific event types or wildcard patterns.
    """

    def __init__(self) -> None:
        self._logger = LoggerManager.get_logger(__name__)
        self._listeners: Dict[str, List[EventListener]] = {}
        self._queue: asyncio.Queue[Event] = asyncio.Queue(maxsize=EVENT_QUEUE_SIZE)
        self._task: asyncio.Task | None = None
        self._running: bool = False

    def subscribe(self, event_type: str, listener: EventListener) -> None:
        """
        Subscribe a listener to a specific event type.

        event_type can be:
            - "tool.executed"
            - "agent.step"
            - "llm.request"
            - "llm.response"
            - "forgecode.memory.write"
            - etc.
        """
        if event_type not in self._listeners:
            self._listeners[event_type] = []
        self._listeners[event_type].append(listener)
        self._logger.debug(f"🔧 [EventBus] Listener subscribed to '{event_type}'.")

    async def emit(self, event_type: str, payload: Dict[str, Any]) -> None:
        """
        Emit an event asynchronously.

        The event will be processed by the background dispatcher.
        """
        event = Event(type=event_type, payload=payload)
        await self._queue.put(event)

    async def _dispatch(self, event: Event) -> None:
        listeners = self._listeners.get(event.type, [])
        if not listeners:
            return
        for listener in listeners:
            try:
                await listener(event)
            except Exception as exc:  # noqa: BLE001
                self._logger.exception(f"💥 [EventBus] Error in listener for '{event.type}': {exc}")

    async def _run_loop(self) -> None:
        self._logger.debug("🔧 [EventBus] Dispatcher loop started.")
        while self._running:
            event = await self._queue.get()
            await self._dispatch(event)
            self._queue.task_done()
        self._logger.debug("🔧 [EventBus] Dispatcher loop stopped.")

    def start(self) -> None:
        """Start the background event dispatcher."""
        if self._running:
            return
        self._running = True
        self._task = asyncio.create_task(self._run_loop())

    async def stop(self) -> None:
        """Stop the background event dispatcher."""
        if not self._running:
            return
        self._running = False
        if self._task:
            await self._queue.join()
            self._task.cancel()
            with contextlib.suppress(asyncio.CancelledError):
                await self._task


# Global event bus instance
event_bus = EventBus()
