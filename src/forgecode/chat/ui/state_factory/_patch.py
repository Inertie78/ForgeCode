# chat/ui/state_factory/_patch.py

"""Patch panel refresh."""

from __future__ import annotations

from typing import Any

from forgecode.chat.ui.panels import PatchPanelData
from forgecode.chat.ui.state import UIState


def refresh_patch_panel(ui_state: UIState, events: list[dict[str, Any]]) -> None:
    """Refresh the Patch panel from bus events.

    Priority 1: ``patch_applied`` with explicit ``data.diff`` (unified diff).
    Priority 2: ``patch_applied`` with ``data.result_preview`` (JSON preview).
    Priority 3: legacy ``patch`` event with ``data.diff``.

    Args:
        ui_state: UIState to update.
        events: Bus history.
    """
    diffs: list[str] = []

    for event in events:
        kind = event.get("kind")
        raw_data = event.get("data", {})
        if not isinstance(raw_data, dict):
            continue

        if kind == "patch_applied":
            diff = raw_data.get("diff")
            if diff:
                diffs.append(str(diff))
                continue

            preview = raw_data.get("result_preview")
            step_type = raw_data.get("step_type", "patch")
            if preview:
                diffs.append(f"[{step_type}] {preview}")
            continue

        if kind == "patch":
            diff = raw_data.get("diff")
            if diff:
                diffs.append(str(diff))

    ui_state.patch = PatchPanelData(
        diff=diffs[-1] if diffs else "(no diff)",
    )
