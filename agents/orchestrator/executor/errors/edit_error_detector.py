# agents/orchestrator/executor/errors/edit_error_detector.py

"""
Détection d'échec d'édition.

Cette fonction est volontairement plus stricte que
`did_test_fail` mais plus large que
`result_has_execution_error`.
"""

from __future__ import annotations

from typing import Any

from tools.base_tool import ToolResult


# ---------------------------------------------------------------------------
# ERROR STATUSES
# ---------------------------------------------------------------------------

_ERROR_STATUSES: frozenset[str] = frozenset({
    "ERROR",
    "FAILED",
    "FAILURE",
    "INVALID",
})


_ERROR_PREFIXES: tuple[str, ...] = (
    "error:",
    "failed:",
    "failure:",
    "exception:",
    "execution error:",
    "executor error:",
)


_ERROR_VALUES: frozenset[str] = frozenset({
    "error",
    "failed",
    "failure",
    "invalid",
    "patch failed",
    "patch application failed",
    "edit failed",
})


# ---------------------------------------------------------------------------
# PUBLIC API
# ---------------------------------------------------------------------------

def edit_has_failed(result: Any) -> bool:
    """
    Détermine si le résultat d'un step 'edit' représente
    un échec d'édition.

    Reconnaît notamment :
        - ERROR: Patch application failed
        - ToolResult(success=False)
        - {"success": False}
        - {"error": "..."}
        - status="FAILED"
        - status="ERROR"

    Args:
        result: Résultat à analyser

    Returns:
        True si échec, False sinon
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
    if result.success is False:
        return True

    metadata = result.metadata or {}

    if metadata.get("success") is False:
        return True

    status = str(metadata.get("status", "")).strip().upper()

    if status in _ERROR_STATUSES:
        return True

    if metadata.get("error"):
        return True

    return False


def _check_string(result: str) -> bool:
    """Vérifie une string."""
    normalized = result.strip().lower()

    if not normalized:
        return False

    if normalized.startswith(_ERROR_PREFIXES):
        return True

    return normalized in _ERROR_VALUES


def _check_dict(result: dict[str, Any]) -> bool:
    """Vérifie un dict."""
    if result.get("success") is False:
        return True

    if result.get("error"):
        return True

    status = str(result.get("status", "")).strip().upper()

    if status in _ERROR_STATUSES:
        return True

    metadata = result.get("metadata")

    if isinstance(metadata, dict):
        if metadata.get("success") is False:
            return True

        if metadata.get("error"):
            return True

        metadata_status = str(
            metadata.get("status", "")
        ).strip().upper()

        if metadata_status in _ERROR_STATUSES:
            return True

    return False


def _check_generic(result: Any) -> bool:
    """Vérifie un objet générique."""
    if getattr(result, "success", None) is False:
        return True

    if getattr(result, "error", None):
        return True

    status = str(
        getattr(result, "status", "")
    ).strip().upper()

    return status in _ERROR_STATUSES
