# agents/orchestrator/handlers/command/executor.py

"""
Exécution du tool sous contrôle du parallélisme.

Responsabilité unique : appeler le tool et gérer les exceptions.
"""

from __future__ import annotations

from typing import Any


# ---------------------------------------------------------------------------
# PUBLIC API
# ---------------------------------------------------------------------------

async def execute_command_tool(
    orch: Any,
    tool: Any,
    args: dict[str, Any],
) -> Any:
    """
    Exécute le tool via orch.run_controlled().

    Args:
        orch: Orchestrateur (fournit run_controlled)
        tool: Tool à exécuter
        args: Arguments

    Returns:
        Résultat du tool OU dict d'erreur
    """
    try:
        return await orch.run_controlled(tool.run(**args))

    except Exception as exc:
        return _build_error_result(exc)


# ---------------------------------------------------------------------------
# HELPERS
# ---------------------------------------------------------------------------

def _build_error_result(
    exc: Exception,
) -> dict[str, Any]:
    """Construit un dict d'erreur depuis une exception."""
    return {
        "success": False,
        "error": str(exc),
        "error_type": "command_execution_error",
        "exception": type(exc).__name__,
    }
