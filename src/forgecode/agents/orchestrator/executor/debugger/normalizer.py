# agents/orchestrator/executor/debugger/normalizer.py

"""
Normalisation du résultat du DebuggerAgent.

Responsabilité unique : convertir tout type de retour
en dictionnaire normalisé.
"""

from __future__ import annotations

import json
from typing import Any

from forgecode.tools.base_tool import ToolResult


# ---------------------------------------------------------------------------
# DEFAULTS
# ---------------------------------------------------------------------------

DEFAULT_VALID: bool = True
DEFAULT_FIX_REQUIRED: bool = True
DEFAULT_FIX_APPLIED: bool = False


# ---------------------------------------------------------------------------
# PUBLIC API
# ---------------------------------------------------------------------------

def normalize_debug_result(
    debug_result: Any,
) -> dict[str, Any]:
    """
    Normalise le résultat du DebuggerAgent en dictionnaire.

    Formats supportés :
        - ToolResult
        - dict
        - JSON string
        - string simple
        - objet arbitraire

    Args:
        debug_result: Résultat brut du debugger

    Returns:
        Dict normalisé avec les clés :
            - valid
            - fix_required
            - fix_applied
            - (optionnel) output, error, etc.
    """
    if isinstance(debug_result, ToolResult):
        normalized = _from_tool_result(debug_result)

    elif isinstance(debug_result, dict):
        normalized = dict(debug_result)

    elif isinstance(debug_result, str):
        normalized = _from_string(debug_result)

    else:
        normalized = _from_generic(debug_result)

    # Appliquer les defaults
    _apply_defaults(normalized)

    return normalized


# ---------------------------------------------------------------------------
# HELPERS
# ---------------------------------------------------------------------------

def _from_tool_result(
    result: ToolResult,
) -> dict[str, Any]:
    """Convertit un ToolResult en dict."""
    try:
        return result.model_dump()
    except AttributeError:
        return {
            "success": result.success,
            "output": result.output,
            "error": result.error,
            "metadata": result.metadata,
        }


def _from_string(result: str) -> dict[str, Any]:
    """Convertit une string en dict."""
    try:
        parsed = json.loads(result)
    except (json.JSONDecodeError, TypeError) as exc:
        return _invalid_json_result(result, exc)

    if isinstance(parsed, dict):
        return parsed

    return _non_object_json_result(result)


def _from_generic(result: Any) -> dict[str, Any]:
    """Convertit un objet générique en dict."""
    return {
        "valid": False,
        "fix_required": True,
        "fix_applied": False,
        "output": result,
        "error": "Debugger returned unsupported result type",
    }


def _invalid_json_result(
    result: str,
    exc: Exception,
) -> dict[str, Any]:
    """Construit un résultat d'erreur JSON invalide."""
    return {
        "valid": False,
        "fix_required": True,
        "fix_applied": False,
        "output": result,
        "error": (
            "Debugger returned invalid JSON: "
            f"{type(exc).__name__}: {exc}"
        ),
    }


def _non_object_json_result(
    result: str,
) -> dict[str, Any]:
    """Construit un résultat d'erreur JSON non-objet."""
    return {
        "valid": False,
        "fix_required": True,
        "fix_applied": False,
        "output": result,
        "error": "Debugger returned non-object JSON",
    }


def _apply_defaults(
    normalized: dict[str, Any],
) -> None:
    """Applique les valeurs par défaut."""
    normalized.setdefault("valid", DEFAULT_VALID)
    normalized.setdefault("fix_required", DEFAULT_FIX_REQUIRED)
    normalized.setdefault("fix_applied", DEFAULT_FIX_APPLIED)
