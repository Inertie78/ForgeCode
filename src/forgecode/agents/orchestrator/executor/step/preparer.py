# agents/orchestrator/executor/step/preparer.py

"""
Préparation d'un step avant exécution.

Responsabilité unique : mettre à jour les métadonnées du step
(timeline, tools_used, last_tool) et retourner (step_type, tool_name).

Note : le logging (`log_step`) et la publication d'events sur
`AgentEventBus` sont faits par `retry_loop._execute_single_step`,
qui a accès au bus. Ne pas logger ici pour éviter les doublons.
"""

from __future__ import annotations

from typing import Any

from ..constants import (
    META_LAST_TOOL_KEY,
    META_TIMELINE_KEY,
    META_TOOLS_USED_KEY,
)


# ---------------------------------------------------------------------------
# PUBLIC API
# ---------------------------------------------------------------------------

def prepare_step(
    step: dict[str, Any],
    exec_ctx: Any,
) -> tuple[str, str | None]:
    """
    Prépare les métadonnées avant exécution du step.

    Args:
        step: Step à préparer
        exec_ctx: ExecutionContext

    Returns:
        (step_type, tool_name)
    """
    step_type = _extract_step_type(step)
    tool_name = _extract_tool_name(step)

    # ⚠️ PAS de log_step ici : déjà fait par retry_loop (avec bus).
    # Sinon → doublon dans les logs console.

    _append_timeline(step_type, tool_name, exec_ctx)
    _record_tool_usage(tool_name, exec_ctx)

    return step_type, tool_name


# ---------------------------------------------------------------------------
# HELPERS
# ---------------------------------------------------------------------------

def _extract_step_type(step: dict[str, Any]) -> str:
    """Extrait le type du step."""
    return str(
        step.get("type") or "unknown"
    )


def _extract_tool_name(step: dict[str, Any]) -> str | None:
    """Extrait le nom du tool."""
    tool_name = step.get("tool")

    if tool_name is None:
        return None

    return str(tool_name)


def _append_timeline(
    step_type: str,
    tool_name: str | None,
    exec_ctx: Any,
) -> None:
    """Ajoute une entrée à la timeline (exec_ctx.meta)."""
    exec_ctx.meta.setdefault(
        META_TIMELINE_KEY,
        [],
    ).append(
        f"[Step] {step_type} | "
        f"Tool={tool_name or '-'}"
    )


def _record_tool_usage(
    tool_name: str | None,
    exec_ctx: Any,
) -> None:
    """Enregistre l'utilisation d'un tool."""
    if not tool_name:
        return

    tools_used = exec_ctx.meta.setdefault(
        META_TOOLS_USED_KEY,
        [],
    )

    if tool_name not in tools_used:
        tools_used.append(tool_name)

    exec_ctx.meta[META_LAST_TOOL_KEY] = tool_name
