# agents/orchestrator/executor/errors/execution_error_detector.py

"""
Détection d'erreur TECHNIQUE d'exécution.

Un échec fonctionnel de test n'est PAS automatiquement
une erreur technique.
"""

from __future__ import annotations

from typing import Any

from forgecode.tools.base_tool import ToolResult

from ..constants import EXECUTION_ERROR_TYPES, STATUS_NO_TESTS


# ---------------------------------------------------------------------------
# ERROR PREFIXES (strings)
# ---------------------------------------------------------------------------

_ERROR_PREFIXES: tuple[str, ...] = (
    "exception:",
    "execution error:",
    "executor error:",
    "error:",
)

_PATCH_ERRORS: tuple[str, ...] = (
    "patch application failed",
    "patch failed",
    "edit failed",
)


# ---------------------------------------------------------------------------
# PUBLIC API
# ---------------------------------------------------------------------------

def result_has_execution_error(result: Any) -> bool:
    """
    Détermine si un résultat représente une erreur TECHNIQUE.

    Args:
        result: Résultat à analyser

    Returns:
        True si erreur technique, False sinon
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
    metadata = result.metadata or {}

    # ⚡ NO_TESTS n'est PAS une erreur technique
    # (pytest retourne 5 lorsqu'aucun test n'est collecté)
    status = str(metadata.get("status", "")).strip().upper()
    if status == STATUS_NO_TESTS:
        return False

    if metadata.get("execution_error") is True:
        return True

    if metadata.get("error_type") in EXECUTION_ERROR_TYPES:
        return True

    error = result.error
    if isinstance(error, str):
        if _string_is_execution_error(error):
            return True

    return result.success is False


def _check_string(result: str) -> bool:
    """Vérifie une string."""
    return _string_is_execution_error(result)


def _check_dict(result: dict[str, Any]) -> bool:
    """Vérifie un dict."""
    if result.get("execution_error") is True:
        return True

    if result.get("error_type") in EXECUTION_ERROR_TYPES:
        return True

    error = result.get("error")

    if isinstance(error, str):
        if _string_is_execution_error(error):
            return True

    metadata = result.get("metadata")

    if isinstance(metadata, dict):
        if metadata.get("execution_error") is True:
            return True

        if metadata.get("error_type") in EXECUTION_ERROR_TYPES:
            return True

    return False


def _check_generic(result: Any) -> bool:
    """Vérifie un objet générique."""
    if getattr(result, "execution_error", False):
        return True

    return getattr(
        result,
        "error_type",
        None,
    ) in EXECUTION_ERROR_TYPES


def _string_is_execution_error(
    error: str,
) -> bool:
    """Vérifie si une string est une erreur technique."""
    normalized = error.strip().lower()

    if not normalized:
        return False

    if normalized.startswith(_ERROR_PREFIXES):
        return True

    for patch_error in _PATCH_ERRORS:
        if patch_error in normalized:
            return True

    return False
