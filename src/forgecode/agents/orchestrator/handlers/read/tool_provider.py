# agents/orchestrator/handlers/read/tool_provider.py

"""
Récupération du tool 'read_file'.

Responsabilité unique : fournir le tool ou une erreur.
"""

from __future__ import annotations

from typing import Any

from .constants import (
    ERROR_TOOL_NOT_FOUND,
    ERROR_TOOLS_UNAVAILABLE,
    READ_TOOL_NAME,
)
from .error_builder import build_error_json


# ---------------------------------------------------------------------------
# RESULT TYPE
# ---------------------------------------------------------------------------

class ReadToolResult:
    """
    Résultat de la récupération du tool.

    Encapsule soit un tool, soit une erreur.
    """

    def __init__(
        self,
        tool: Any = None,
        error: str | None = None,
    ) -> None:
        self._tool = tool
        self._error = error

    @property
    def tool(self) -> Any:
        """Retourne le tool (None si erreur)."""
        return self._tool

    @property
    def ok(self) -> bool:
        """True si le tool est disponible."""
        return self._tool is not None

    @property
    def error(self) -> str | None:
        """Retourne l'erreur (None si succès)."""
        return self._error

    def get_error(self) -> str:
        """
        Retourne l'erreur en garantissant qu'elle existe.

        Returns:
            La chaîne JSON d'erreur

        Raises:
            RuntimeError: Si aucune erreur n'est présente
        """
        if self._error is None:
            raise RuntimeError(
                "ReadToolResult has no error"
            )
        return self._error


# ---------------------------------------------------------------------------
# PUBLIC API
# ---------------------------------------------------------------------------

def get_read_tool(
    orch: Any,
) -> ReadToolResult:
    """
    Récupère le tool 'read_file' depuis l'orchestrateur.

    Args:
        orch: Orchestrateur

    Returns:
        ReadToolResult avec tool OU error
    """
    tools = _get_tools_registry(orch)

    if tools is None:
        return ReadToolResult(
            error=build_error_json(ERROR_TOOLS_UNAVAILABLE)
        )

    tool = _find_read_tool(tools)

    if tool is None:
        return ReadToolResult(
            error=build_error_json(ERROR_TOOL_NOT_FOUND)
        )

    return ReadToolResult(tool=tool)


# ---------------------------------------------------------------------------
# HELPERS
# ---------------------------------------------------------------------------

def _get_tools_registry(orch: Any) -> Any | None:
    """Récupère le registre des tools."""
    if orch is None:
        return None

    return getattr(orch, "tools", None)


def _find_read_tool(tools: Any) -> Any | None:
    """Cherche le tool 'read_file' dans le registre."""
    try:
        return tools.get(READ_TOOL_NAME)
    except (AttributeError, KeyError):
        return None
