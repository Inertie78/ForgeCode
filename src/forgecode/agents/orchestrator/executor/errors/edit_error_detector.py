# agents/orchestrator/executor/errors/edit_error_detector.py

"""
Détection d'échec d'édition.

Cette fonction est volontairement plus stricte que
`did_test_fail` mais plus large que
`result_has_execution_error`.

Gère trois formats de résultats :
    - ToolResult (objet)
    - str (brute ou JSON-encodée)
    - dict (direct ou JSON-encodé en str)
"""

from __future__ import annotations

import json
from typing import Any

from forgecode.tools.base_tool import ToolResult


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
        - '"ERROR: No patch generated"' (string JSON-encodée)
        - '{"success": false, "error": "..."}' (dict JSON-encodé)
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
# HELPERS - DISPATCH
# ---------------------------------------------------------------------------

def _strip_json_quotes(value: str) -> str:
    """
    Si `value` est une string JSON-encodée (entourée de guillemets),
    retourne la string décodée. Sinon, retourne `value`.

    Exemples :
        '"ERROR: No patch generated"'  → 'ERROR: No patch generated'
        'ERROR: No patch generated'    → 'ERROR: No patch generated'
        '"Done."'                       → 'Done.'
    """
    stripped = value.strip()

    if len(stripped) < 2:
        return value

    if not (stripped.startswith('"') and stripped.endswith('"')):
        return value

    try:
        decoded = json.loads(stripped)
        if isinstance(decoded, str):
            return decoded
    except (json.JSONDecodeError, ValueError):
        pass

    return value


def _try_parse_json_dict(value: str) -> dict[str, Any] | None:
    """
    Si `value` est une string JSON encodant un dict,
    retourne le dict décodé. Sinon, retourne None.
    """
    stripped = value.strip()

    if not (stripped.startswith("{") and stripped.endswith("}")):
        return None

    try:
        decoded = json.loads(stripped)
        if isinstance(decoded, dict):
            return decoded
    except (json.JSONDecodeError, ValueError):
        pass

    return None


# ---------------------------------------------------------------------------
# HELPERS - TOOL RESULT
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


# ---------------------------------------------------------------------------
# HELPERS - STRING
# ---------------------------------------------------------------------------

def _check_string(result: str) -> bool:
    """
    Vérifie une string.

    Gère trois cas :
        1. String JSON-encodant un dict → délégué à _check_dict.
        2. String JSON-encodée (guillemets) → décodée puis analysée.
        3. String brute → analysée directement.
    """
    # Cas 1 : string JSON-encodant un dict
    parsed_dict = _try_parse_json_dict(result)
    if parsed_dict is not None:
        return _check_dict(parsed_dict)

    # Cas 2 & 3 : string (JSON-encodée ou brute)
    normalized = _strip_json_quotes(result).strip().lower()

    if not normalized:
        return False

    if normalized.startswith(_ERROR_PREFIXES):
        return True

    return normalized in _ERROR_VALUES


# ---------------------------------------------------------------------------
# HELPERS - DICT
# ---------------------------------------------------------------------------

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


# ---------------------------------------------------------------------------
# HELPERS - GENERIC
# ---------------------------------------------------------------------------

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


__all__ = ["edit_has_failed"]
