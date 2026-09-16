# agents/orchestrator/handlers/test/tool_provider.py

"""
Récupération du tool de test depuis l'orchestrateur.
"""

from __future__ import annotations

from typing import Any, TypedDict

from .constants import DEFAULT_TOOL_NAME


# ---------------------------------------------------------------------------
# TYPES
# ---------------------------------------------------------------------------

class ToolError(TypedDict):
    """Structure d'erreur du tool provider."""
    success: bool
    error: str
    error_type: str


# ---------------------------------------------------------------------------
# RESULT
# ---------------------------------------------------------------------------

class ToolProviderResult:
    """
    Résultat de la récupération du tool.

    Encapsule soit un tool, soit une erreur.
    """

    def __init__(
        self,
        tool: Any = None,
        tool_name: str = "",
        error: ToolError | None = None,
    ) -> None:
        self._tool = tool
        self._tool_name = tool_name
        self._error = error

    @property
    def tool(self) -> Any:
        """Retourne le tool (None si échec)."""
        return self._tool

    @property
    def tool_name(self) -> str:
        """Retourne le nom du tool."""
        return self._tool_name

    @property
    def error(self) -> ToolError | None:
        """Retourne l'erreur (None si succès)."""
        return self._error

    @property
    def ok(self) -> bool:
        """True si le tool est disponible."""
        return self._tool is not None

    @property
    def failed(self) -> bool:
        """True si erreur."""
        return self._error is not None

    def get_error(self) -> ToolError:
        """
        Retourne l'erreur en garantissant qu'elle existe.

        Returns:
            La structure d'erreur

        Raises:
            RuntimeError: Si aucune erreur n'est présente
        """
        if self._error is None:
            raise RuntimeError(
                "ToolProviderResult has no error"
            )
        return self._error


# ---------------------------------------------------------------------------
# PUBLIC API
# ---------------------------------------------------------------------------

def get_test_tool(
    orch: Any,
    step: dict[str, Any],
) -> ToolProviderResult:
    """
    Récupère le tool de test depuis l'orchestrateur.

    Args:
        orch: Orchestrateur
        step: Step contenant éventuellement le nom du tool

    Returns:
        ToolProviderResult avec tool OU error
    """
    # 1. Vérifier l'orchestrateur
    if orch is None:
        return _error_result(
            error_type="orchestrator_unavailable",
            message="Orchestrator is unavailable",
        )

    # 2. Récupérer les tools
    tools = getattr(orch, "tools", None)

    if tools is None:
        return _error_result(
            error_type="tools_unavailable",
            message="Orchestrator tools are unavailable",
        )

    # 3. Résoudre le nom du tool
    tool_name = step.get("tool") or DEFAULT_TOOL_NAME

    # 4. Récupérer le tool
    tool = _find_tool(tools, tool_name)

    if tool is None:
        return _error_result(
            error_type="tool_unavailable",
            message=f"Tool '{tool_name}' not found",
            tool_name=tool_name,
        )

    return ToolProviderResult(
        tool=tool,
        tool_name=tool_name,
    )


# ---------------------------------------------------------------------------
# HELPERS
# ---------------------------------------------------------------------------

def _find_tool(
    tools: Any,
    tool_name: str,
) -> Any | None:
    """Cherche le tool dans le registry."""
    try:
        return tools.get(tool_name)
    except AttributeError:
        return None


def _error_result(
    error_type: str,
    message: str,
    tool_name: str = "",
) -> ToolProviderResult:
    """Construit un résultat d'erreur."""
    error: ToolError = {
        "success": False,
        "error": message,
        "error_type": error_type,
    }

    return ToolProviderResult(
        tool_name=tool_name,
        error=error,
    )
