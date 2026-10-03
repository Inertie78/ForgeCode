# agents/orchestrator/handlers/ast_edit/tool_provider.py

"""
Récupération du tool 'ast_edit'.

Responsabilité unique : fournir le tool ou une erreur.
"""

from __future__ import annotations

from typing import Any

from .constants import (
    AST_TOOL_NAME,
    ERROR_TOOL_NOT_FOUND,
    ERROR_TOOLS_UNAVAILABLE,
)
from .error_builder import build_error_json


# ---------------------------------------------------------------------------
# RESULT TYPE
# ---------------------------------------------------------------------------

class AstToolResult:
    """Résultat de la récupération du tool."""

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
        """Retourne l'erreur en garantissant qu'elle existe."""
        if self._error is None:
            raise RuntimeError(
                "AstToolResult has no error"
            )
        return self._error


# ---------------------------------------------------------------------------
# PUBLIC API
# ---------------------------------------------------------------------------

def get_ast_tool(
    orch: Any,
) -> AstToolResult:
    """
    Récupère le tool 'ast_edit' depuis l'orchestrateur.

    Args:
        orch: Orchestrateur

    Returns:
        AstToolResult avec tool OU error
    """
    tools = _get_tools_registry(orch)

    if tools is None:
        return AstToolResult(
            error=build_error_json(ERROR_TOOLS_UNAVAILABLE)
        )

    tool = _find_ast_tool(tools)

    if tool is None:
        return AstToolResult(
            error=build_error_json(ERROR_TOOL_NOT_FOUND)
        )

    return AstToolResult(tool=tool)


# ---------------------------------------------------------------------------
# HELPERS
# ---------------------------------------------------------------------------

def _get_tools_registry(orch: Any) -> Any | None:
    """Récupère le registre des tools."""
    if orch is None:
        return None

    return getattr(orch, "tools", None)


def _find_ast_tool(tools: Any) -> Any | None:
    """Cherche le tool 'ast_edit' dans le registre."""
    try:
        return tools.get(AST_TOOL_NAME)
    except (AttributeError, KeyError):
        return None
