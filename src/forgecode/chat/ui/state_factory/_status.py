# chat/ui/state_factory/_status.py

"""Status panel refresh (execution context or bus)."""

from __future__ import annotations

from typing import Any

from forgecode.chat.ui.panels import StatusPanelData
from forgecode.chat.ui.state import UIState

from ._common import _get_git_branch, _safe_get


def _status_from_execution_context(
    execution_context: Any,
    branch: str | None,
) -> StatusPanelData:
    """Build StatusPanelData from an ExecutionContext."""
    agent = _safe_get(execution_context, "current_agent", "Unknown")
    step = _safe_get(execution_context, "step", 0)
    mode = _safe_get(execution_context, "mode", "interactive")
    return StatusPanelData(
        agent=str(agent) if agent is not None else "Unknown",
        step=int(step) if step is not None else 0,
        mode=str(mode) if mode is not None else "interactive",
        branch=branch,
    )


def _status_from_bus(bus: Any, branch: str | None) -> StatusPanelData:
    """Build StatusPanelData from bus events."""
    events = bus.history()
    step = sum(1 for e in events if e.kind.value == "step_started")

    agent = "MainAgent"
    for e in reversed(events):
        if e.kind.value in (
            "step_started",
            "plan_started",
            "review_started",
            "patch_applied",
        ):
            agent = e.agent
            break

    mode = (
        "auto"
        if any(e.kind.value == "plan_started" for e in events)
        else "interactive"
    )

    return StatusPanelData(
        agent=agent,
        step=step,
        mode=mode,
        branch=branch,
    )


def refresh_status_panel(ui_state: UIState, ctx: Any) -> None:
    """Refresh the Status panel (agent / step / mode / branch)."""
    orch = _safe_get(ctx, "orchestrator")
    bus = _safe_get(orch, "event_bus")
    workspace_root = _safe_get(ctx, "workspace_root")
    branch = _get_git_branch(workspace_root)

    execution_context = _safe_get(orch, "execution_context")
    if execution_context is not None:
        ui_state.status = _status_from_execution_context(execution_context, branch)
        return

    if bus is None:
        ui_state.status = StatusPanelData(
            agent="MainAgent",
            step=0,
            mode="interactive",
            branch=branch,
        )
        return

    ui_state.status = _status_from_bus(bus, branch)
