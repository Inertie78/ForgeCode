# chat/ui/state_factory/_memory.py

"""Memory + Timeline panel refresh."""

from __future__ import annotations

from typing import Any

from forgecode.chat.ui.panels import MemoryPanelData, TimelinePanelData
from forgecode.chat.ui.state import UIState

from ._common import _extract_snippet


def refresh_memory_and_timeline(
    ui_state: UIState,
    events: list[dict[str, Any]],
) -> None:
    """Refresh the memory (short/long) and timeline panels.

    Args:
        ui_state: UIState to update.
        events: Bus history (list of event dicts).
    """
    current_short = len(events)
    prev_long = getattr(ui_state.memory, "long_term", 0) or 0
    new_long = max(prev_long, current_short)

    ui_state.memory = MemoryPanelData(
        short_term=current_short,
        long_term=new_long,
    )

    formatted: list[str] = []
    for idx, event in enumerate(events, start=1):
        agent = str(event.get("agent", "?"))
        kind = str(event.get("kind", "?"))

        raw_data = event.get("data", {})
        data = raw_data if isinstance(raw_data, dict) else {}

        seq = event.get("sequence")
        step = data.get("step")

        if seq is not None:
            label = f"[{idx}] {agent} :: {kind} (#{seq})"
        elif step is not None:
            label = f"[{idx}] step {step} :: {agent} :: {kind}"
        else:
            label = f"[{idx}] {agent} :: {kind}"

        snippet = _extract_snippet(kind, data)
        if snippet:
            label += f" | {snippet[:80]}"

        formatted.append(label)

    ui_state.timeline = TimelinePanelData(events=formatted, scroll=0)
