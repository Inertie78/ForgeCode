# chat/ui/state_factory/_context.py

"""Context panel refresh (session stats or bus fallback)."""

from __future__ import annotations

import re
from typing import Any

from forgecode.chat.ui.panels import ContextPanelData
from forgecode.chat.ui.state import UIState
from forgecode.core.config import get_settings

from ._common import _safe_get


def _context_from_session_stats(cm: Any) -> tuple[list[str], int] | None:
    """Extract (files, tokens) from ContextManager session stats."""
    get_stats = _safe_get(cm, "get_session_stats")
    if callable(get_stats):
        try:
            stats = get_stats()
            if isinstance(stats, dict):
                return (
                    list(stats.get("files") or []),
                    int(stats.get("tokens") or 0),
                )
        except Exception:
            pass

    files_attr = _safe_get(cm, "session_files")
    tokens_attr = _safe_get(cm, "session_tokens")
    if files_attr is not None or tokens_attr is not None:
        return (list(files_attr or []), int(tokens_attr or 0))
    return None


def _context_from_bus(orch: Any) -> tuple[list[str], int]:
    """Extract (files, tokens) from bus events (fallback).

    Priority 1: ``patch_applied`` with explicit ``data.path``.
    Priority 2: legacy ``step_completed`` with ``result_preview``.
    """
    bus = _safe_get(orch, "event_bus")
    if bus is None:
        return ([], 0)

    paths_set: set[str] = set()
    for event in bus.history():
        kind = event.kind.value if hasattr(event, "kind") else ""

        if kind == "patch_applied":
            data = getattr(event, "data", {}) or {}
            path = data.get("path")
            if path:
                paths_set.add(str(path))
            continue

        if kind == "step_completed":
            data = getattr(event, "data", {}) or {}
            preview = str(data.get("result_preview", ""))
            for m in re.finditer(r'"path"\s*:\s*"([^"]+)"', preview):
                paths_set.add(m.group(1))

    files = sorted(paths_set)
    return (files, len(files) * 100)


def refresh_context_panel(ui_state: UIState, ctx: Any) -> None:
    """Refresh the Context panel.

    Priority 1: ContextManager session stats (if available).
    Priority 2: bus events (patch_applied + legacy previews).

    Args:
        ui_state: UIState to update.
        ctx: CLIContext (holds orchestrator, workspace_root, etc.).
    """
    orch = _safe_get(ctx, "orchestrator")
    components = _safe_get(orch, "components")
    cm = (
        _safe_get(ctx, "context_manager")
        or _safe_get(components, "context_manager")
    )

    loaded_files: list[str] = []
    tokens_used = 0

    if cm is not None:
        result = _context_from_session_stats(cm)
        if result is not None:
            loaded_files, tokens_used = result

    if not loaded_files:
        loaded_files, tokens_used = _context_from_bus(orch)

    ui_state.context = ContextPanelData(
        loaded_files=loaded_files,
        tokens_used=tokens_used,
        context_window=get_settings().context_window,
    )
