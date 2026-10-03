# agents/orchestrator/handlers/command/tool_provider.py

"""
Récupération du tool depuis l'orchestrateur.

Responsabilité unique : fournir le tool ou None.
"""

from __future__ import annotations

from typing import Any


# ---------------------------------------------------------------------------
# PUBLIC API
# ---------------------------------------------------------------------------

def get_command_tool(
    orch: Any,
    tool_name: str,
) -> Any | None:
    """
    Récupère un tool depuis l'orchestrateur.

    Args:
        orch: Orchestrateur
        tool_name: Nom du tool

    Returns:
        Le tool si trouvé et callable, None sinon
    """
    tool = _find_tool(orch, tool_name)

    if tool is None:
        return None

    if not _is_callable(tool):
        return None

    return tool


# ---------------------------------------------------------------------------
# HELPERS
# ---------------------------------------------------------------------------

def _find_tool(
    orch: Any,
    tool_name: str,
) -> Any | None:
    """Cherche le tool dans orch.tools."""
    if orch is None:
        return None

    tools = getattr(orch, "tools", None)

    if tools is None:
        return None

    try:
        return tools.get(tool_name)
    except (AttributeError, KeyError):
        return None


def _is_callable(tool: Any) -> bool:
    """Vérifie que le tool a une méthode run callable."""
    run_method = getattr(tool, "run", None)
    return callable(run_method)
