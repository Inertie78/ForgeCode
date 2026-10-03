# agents/orchestrator/handlers/test/executor.py

"""
Exécution du tool de test.

Responsabilité unique : appeler le tool et gérer les exceptions.
"""

from __future__ import annotations

from typing import Any


# ---------------------------------------------------------------------------
# PUBLIC API
# ---------------------------------------------------------------------------

async def execute_test_tool(
    tool: Any,
    kwargs: dict[str, Any],
) -> Any:
    """
    Exécute le tool de test avec les arguments donnés.

    Gère les exceptions et retourne un dict d'erreur en cas d'échec.

    Args:
        tool: Instance du tool
        kwargs: Arguments pour le tool

    Returns:
        Résultat du tool OU dict d'erreur
    """
    try:
        return await tool.run(**kwargs)

    except Exception as exc:
        return _build_exception_result(exc)


# ---------------------------------------------------------------------------
# HELPERS
# ---------------------------------------------------------------------------

def _build_exception_result(
    exc: Exception,
) -> dict[str, Any]:
    """Construit un dict d'erreur depuis une exception."""
    return {
        "success": False,
        "error": str(exc),
        "error_type": "test_tool_exception",
        "exception": type(exc).__name__,
    }
