# agents/orchestrator/executor/errors/error_detector.py

"""
Détection générique d'erreur.

Responsabilité unique : déterminer si un résultat
représente une erreur (tous types confondus).
"""

from __future__ import annotations

from typing import Any

from forgecode.tools.base_tool import ToolResult


# ---------------------------------------------------------------------------
# PUBLIC API
# ---------------------------------------------------------------------------

def result_has_error(result: Any) -> bool:
    """
    Retourne True si un résultat représente une erreur.

    Compatible avec :
        - None
        - str
        - dict
        - ToolResult
        - objets arbitraires exposant success/error/status

    Args:
        result: Résultat à analyser

    Returns:
        True si erreur, False sinon
    """
    if result is None:
        return False

    if isinstance(result, ToolResult):
        return _check_tool_result(result)

    if isinstance(result, str):
        return _check_string(result)

    if isinstance(result, dict):
        return _check_dict(result)

    return _check_generic(result)


# ---------------------------------------------------------------------------
# HELPERS
# ---------------------------------------------------------------------------

def _check_tool_result(result: ToolResult) -> bool:
    """Vérifie un ToolResult."""
    return result.success is False


def _check_string(result: str) -> bool:
    """Vérifie une string."""
    normalized = result.strip().lower()

    if not normalized:
        return False

    error_prefixes = (
        "error:",
        "failed:",
        "failure:",
        "exception:",
    )

    error_values = {
        "error",
        "failed",
        "failure",
        "invalid",
    }

    return (
        normalized.startswith(error_prefixes)
        or normalized in error_values
    )


def _check_dict(result: dict[str, Any]) -> bool:
    """Vérifie un dict."""
    if result.get("success") is False:
        return True

    if result.get("error"):
        return True

    status = str(result.get("status", "")).strip().lower()

    return status in {
        "failed",
        "failure",
        "error",
        "invalid",
    }


def _check_generic(result: Any) -> bool:
    """Vérifie un objet générique."""
    if getattr(result, "success", None) is False:
        return True

    if getattr(result, "error", None):
        return True

    status = str(
        getattr(result, "status", "")
    ).strip().lower()

    return status in {
        "failed",
        "failure",
        "error",
        "invalid",
    }
