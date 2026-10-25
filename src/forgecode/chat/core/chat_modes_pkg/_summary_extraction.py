# chat/core/chat_modes_pkg/_summary_extraction.py

"""Extraction des métadonnées depuis les events du bus.

Responsabilité unique : extraire les informations structurées
(fichiers, tools, review, erreurs) depuis les events bruts
du ``AgentEventBus``.

Toutes les fonctions sont pures (pas d'effets de bord) et
testables en isolation.
"""

from __future__ import annotations

import re
from typing import Any


# Fallback regex pour extraire "path" d'un result_preview (legacy events)
_PATH_IN_PREVIEW = re.compile(r'"path"\s*:\s*"([^"]+)"')


# ---------------------------------------------------------------------------
# FILES
# ---------------------------------------------------------------------------


def extract_files_from_events(events: list[Any]) -> list[str]:
    """Extrait la liste des fichiers modifiés depuis les events.

    Priorité 1 : ``data.path`` explicite (nouveau format logger.py).
    Priorité 2 : regex sur ``data.result_preview`` (legacy).

    Args:
        events: Events du bus (liste de dicts).

    Returns:
        Liste dédupliquée des chemins de fichiers modifiés.
    """
    files: list[str] = []
    for e in events:
        if e.kind.value != "patch_applied":
            continue

        data = e.data or {}

        path = data.get("path")
        if path:
            p = str(path)
            if p not in files:
                files.append(p)
            continue

        preview = str(data.get("result_preview", ""))
        for m in _PATH_IN_PREVIEW.finditer(preview):
            p = m.group(1)
            if p not in files:
                files.append(p)

    return files


# ---------------------------------------------------------------------------
# TOOLS
# ---------------------------------------------------------------------------


def _extract_tools_from_tool_invoked(events: list[Any]) -> list[str]:
    """Extrait les tools depuis les events ``tool_invoked``."""
    tools: list[str] = []
    for e in events:
        if e.kind.value != "tool_invoked":
            continue
        tool = (e.data or {}).get("tool")
        if tool and tool not in tools:
            tools.append(str(tool))
    return tools


def _extract_tools_from_step_started(events: list[Any]) -> list[str]:
    """Extrait les tools depuis les events ``step_started`` (fallback)."""
    tools: list[str] = []
    for e in events:
        if e.kind.value != "step_started":
            continue
        tool = (e.data or {}).get("tool")
        if tool and tool != "-" and tool not in tools:
            tools.append(str(tool))
    return tools


def extract_tools_from_events(events: list[Any]) -> list[str]:
    """Extrait la liste des tools utilisés depuis les events.

    Priorité 1 : events ``tool_invoked`` (émis par logger.log_step).
    Priorité 2 : events ``step_started`` avec ``data.tool != "-"``.

    Args:
        events: Events du bus.

    Returns:
        Liste dédupliquée des tools utilisés.
    """
    tools = _extract_tools_from_tool_invoked(events)
    if not tools:
        tools = _extract_tools_from_step_started(events)
    return tools


# ---------------------------------------------------------------------------
# REVIEW
# ---------------------------------------------------------------------------


def extract_review_verdict(
    events: list[Any],
    step_count: int,
    step_failed: int,
) -> str | None:
    """Extrait le verdict de review.

    Priorité :
        1. event ``review_completed`` avec ``data.verdict``
        2. event ``review_rejected``
        3. fallback : ``approved`` si 0 échec, ``failed`` sinon

    Args:
        events: Events du bus.
        step_count: Nombre de steps exécutés.
        step_failed: Nombre de steps en échec.

    Returns:
        Verdict (str) ou None si aucun verdict ne peut être déterminé.
    """
    for e in events:
        if e.kind.value == "review_completed":
            verdict = (e.data or {}).get("verdict")
            if verdict is not None:
                return str(verdict)

    for e in events:
        if e.kind.value == "review_rejected":
            return "rejected"

    if step_count > 0:
        return "approved" if step_failed == 0 else "failed"

    return None


# ---------------------------------------------------------------------------
# ERRORS
# ---------------------------------------------------------------------------


def _find_first_error(events: list[Any], kind: str) -> str | None:
    """Retourne le premier ``error`` d'un event du kind donné.

    Args:
        events: Events du bus.
        kind: Kind d'event à chercher (ex: "step_failed").

    Returns:
        Message d'erreur (str) ou None.
    """
    for e in events:
        if e.kind.value != kind:
            continue
        err = (e.data or {}).get("error")
        if err:
            return str(err)
    return None


def extract_failure_details(
    events: list[Any],
) -> tuple[str | None, bool]:
    """Extrait les détails d'échec.

    Args:
        events: Events du bus.

    Returns:
        Tuple (error_message_or_None, rollback_done_bool).
    """
    error_msg = _find_first_error(events, "step_failed")
    if error_msg is None:
        error_msg = _find_first_error(events, "plan_failed")

    rollback_done = any(e.kind.value == "rollback" for e in events)

    return error_msg, rollback_done


# ---------------------------------------------------------------------------
# STEPS
# ---------------------------------------------------------------------------


def count_steps(plan_events: list[Any]) -> tuple[int, int]:
    """Retourne (step_count, step_failed) pour un plan.

    Args:
        plan_events: Events du plan.

    Returns:
        Tuple (nombre de steps, nombre de steps en échec).
    """
    step_count = sum(
        1 for e in plan_events if e.kind.value == "step_started"
    )
    step_failed = sum(
        1 for e in plan_events if e.kind.value == "step_failed"
    )
    return step_count, step_failed


def get_plan_events(events: list[Any]) -> list[Any]:
    """Retourne les events du dernier plan (ou tous si aucun ``plan_started``).

    Args:
        events: Events du bus.

    Returns:
        Events du dernier plan.
    """
    last_plan_idx = -1
    for idx, e in enumerate(events):
        if e.kind.value == "plan_started":
            last_plan_idx = idx
    return events[last_plan_idx:] if last_plan_idx >= 0 else events


__all__ = [
    "count_steps",
    "extract_failure_details",
    "extract_files_from_events",
    "extract_review_verdict",
    "extract_tools_from_events",
    "get_plan_events",
]
