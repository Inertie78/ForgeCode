# agents/orchestrator/handlers/edit/dispatcher.py

"""
Dispatcher pour les handlers EDIT.

Responsabilité unique : router un step vers le bon handler.
"""

from __future__ import annotations

from typing import Any

from .constants import (
    ERROR_NO_TOOL,
    ERROR_UNKNOWN_TOOL_TEMPLATE,
    KNOWN_EDIT_TOOLS,
    TOOL_KEY,
)
from .error_builder import build_error_json
from .registry import get_edit_handler


# ---------------------------------------------------------------------------
# PUBLIC API
# ---------------------------------------------------------------------------

async def dispatch_edit(
    orch: Any,
    step: dict[str, Any],
    meta: dict[str, Any],
) -> str:
    """
    Dispatche un step EDIT vers le bon handler.

    Args:
        orch: Orchestrateur
        step: Step avec 'tool'
        meta: Métadonnées

    Returns:
        JSON encodé
    """
    tool_name = step.get(TOOL_KEY, "")

    if not tool_name:
        return build_error_json(
            ERROR_NO_TOOL,
            error_type="missing_tool",
        )

    handler = get_edit_handler(tool_name)

    if handler is None:
        return _unknown_tool_error(tool_name)

    return await handler.run(orch, step, meta)


# ---------------------------------------------------------------------------
# HELPERS
# ---------------------------------------------------------------------------

def _unknown_tool_error(tool_name: str) -> str:
    """Construit l'erreur pour un tool inconnu."""
    return build_error_json(
        ERROR_UNKNOWN_TOOL_TEMPLATE.format(
            tool_name=tool_name,
        ),
        error_type="unknown_tool",
        available_tools=list(KNOWN_EDIT_TOOLS),
    )
