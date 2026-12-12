# tests/chat/tui/_fakes.py

"""Fakes réutilisables pour les tests TUI (FakeTUI, FakeBus)."""
from __future__ import annotations

from typing import Any
from unittest.mock import MagicMock

from forgecode.chat.tui.layout.status_bar import UIState


class FakeTUI:
    """Stand-in minimal de ChatTUI pour tester consumer/dispatch."""

    def __init__(self) -> None:
        self.state = UIState()
        self.rendered: list[Any] = []
        self.app = MagicMock()

    def append_rendered(self, ft: Any) -> None:
        self.rendered.append(ft)

    def rendered_text(self) -> str:
        out: list[str] = []
        for ft in self.rendered:
            out.append("".join(t for _, t in ft))
        return "\n".join(out)


class FakeBus:
    """Stand-in minimal de AgentEventBus (subscribe_loop + emit).

    `emit()` prend un LoopEvent et le sérialise en dict avant de
    l'envoyer aux listeners — comme le fait le vrai AgentEventBus
    (via `to_dict(event)`).
    """

    def __init__(self) -> None:
        self._listeners: dict[Any, list[Any]] = {}
        self.history: list[Any] = []

    def subscribe_loop(self, event_type: Any, listener: Any) -> None:
        self._listeners.setdefault(event_type, []).append(listener)

    def emit(self, event: Any) -> None:
        """Sérialise l'événement en dict et notifie les listeners."""
        from forgecode.core.events.serialization import to_dict

        payload = to_dict(event)
        self.history.append(payload)
        for listener in self._listeners.get(event.event_type, []):
            listener(payload)
