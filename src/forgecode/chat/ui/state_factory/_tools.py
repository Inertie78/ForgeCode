# chat/ui/state_factory/_tools.py

"""Tools panel refresh."""

from __future__ import annotations

from typing import Any

from forgecode.chat.ui.panels import ToolsPanelData
from forgecode.chat.ui.state import UIState


def _tool_from_event(event: dict[str, Any]) -> str | None:
    """Extract a tool name from an event (bus or legacy).

    Args:
        event: Event dict.

    Returns:
        Tool name, or None.
    """
    kind = event.get("kind")
    data = event.get("data", {})
    if not isinstance(data, dict):
        return None

    if kind in ("tool_invoked", "tool_result"):
        tool = data.get("tool")
        return str(tool) if tool else None

    if kind == "step_started":
        tool = data.get("tool")
        if tool and tool != "-":
            return str(tool)

    return None


def refresh_tools_panel(ui_state: UIState, events: list[dict[str, Any]]) -> None:
    """Refresh the Tools panel from bus events.

    Deduplicates tools while preserving order of first appearance.

    Args:
        ui_state: UIState to update.
        events: Bus history.
    """
    tools: list[str] = []
    for event in events:
        tool = _tool_from_event(event)
        if tool:
            tools.append(tool)

    unique_tools = list(dict.fromkeys(tools))
    ui_state.tools = ToolsPanelData(
        used_tools=unique_tools,
        last_tool=unique_tools[-1] if unique_tools else None,
    )
