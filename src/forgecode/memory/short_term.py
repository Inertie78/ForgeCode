# memory/short_term.py

from __future__ import annotations
import asyncio
from typing import Any, Dict, List


class ShortTermMemory:
    """
    Mémoire courte durée pour les agents (Bloc 4).
    Stocke les événements ReAct :
    - Thought
    - Action
    - Observation
    - Reflection
    """

    def __init__(self) -> None:
        self._events: List[Dict[str, Any]] = []
        self._lock = asyncio.Lock()

    async def add_event(self, agent: str, kind: str, data: Dict[str, Any]) -> None:
        async with self._lock:
            self._events.append({
                "agent": agent,
                "kind": kind,
                "data": data,
            })

    async def get_events(self) -> List[Dict[str, Any]]:
        async with self._lock:
            return list(self._events)

    async def clear(self) -> None:
        async with self._lock:
            self._events.clear()
