# agents/orchestrator/handlers/search/tool_provider.py

"""
Récupération du tool de recherche depuis l'orchestrateur.

Responsabilité unique : fournir le tool 'search_in_files'
ou un message d'erreur si indisponible.
"""

from __future__ import annotations

from typing import Any

from .constants import (
    ERROR_TOOL_NOT_FOUND,
    ERROR_TOOLS_UNAVAILABLE,
    SEARCH_TOOL_NAME,
)
from .error_builder import build_error_json


# ---------------------------------------------------------------------------
# PUBLIC API
# ---------------------------------------------------------------------------

def get_search_tool(orch: Any) -> Any | str:
    """
    Récupère le tool 'search_in_files' depuis l'orchestrateur.

    Args:
        orch: Orchestrateur contenant les tools

    Returns:
        - Le tool si disponible
        - str (JSON d'erreur) sinon

    Examples:
        >>> get_search_tool(orchestrator_with_tool)
        <SearchInFilesTool object>

        >>> get_search_tool(orchestrator_without_tools)
        '{"error": "Orchestrator tools unavailable"}'
    """
    tools = _get_tools_registry(orch)

    if tools is None:
        return build_error_json(ERROR_TOOLS_UNAVAILABLE)

    tool = _find_tool(tools)

    if tool is None:
        return build_error_json(ERROR_TOOL_NOT_FOUND)

    return tool


# ---------------------------------------------------------------------------
# HELPERS
# ---------------------------------------------------------------------------

def _get_tools_registry(orch: Any) -> Any | None:
    """
    Récupère le registre des tools depuis l'orchestrateur.

    Args:
        orch: Orchestrateur

    Returns:
        Le registre des tools, ou None
    """
    return getattr(orch, "tools", None)


def _find_tool(tools: Any) -> Any | None:
    """
    Cherche le tool de recherche dans le registre.

    Args:
        tools: Registre des tools

    Returns:
        Le tool si trouvé, None sinon
    """
    try:
        return tools.get(SEARCH_TOOL_NAME)
    except (AttributeError, KeyError):
        return None
