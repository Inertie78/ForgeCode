# agents/orchestrator/step_dispatcher/errors.py

"""Détection d'erreurs dans les résultats de handlers."""

from __future__ import annotations

from typing import Any


def _is_error_string(result: str) -> bool:
    """True si la chaîne ressemble à une erreur."""
    normalized = result.strip().lower()

    return (
        normalized.startswith("error:")
        or normalized.startswith("failed:")
        or normalized.startswith("exception:")
        or normalized in {"error", "failed", "failure"}
    )


def _is_error_dict(result: dict[str, Any]) -> bool:
    """True si le dict signale une erreur."""
    if result.get("success") is False:
        return True

    if result.get("error"):
        return True

    return result.get("status") in {"failed", "error", "invalid"}


def _is_error_object(result: Any) -> bool:
    """True si l'objet expose success/error/status signalant une erreur."""
    if getattr(result, "success", None) is False:
        return True

    if getattr(result, "error", None):
        return True

    return getattr(result, "status", None) in {"failed", "error", "invalid"}


def result_is_error(result: Any) -> bool:
    """
    Détermine si un résultat correspond à une erreur.

    Supporte :
        - dict
        - ToolResult
        - objets possédant success/error/status
        - chaînes d'erreur simples
    """
    if result is None:
        return False

    if isinstance(result, str):
        return _is_error_string(result)

    if isinstance(result, dict):
        return _is_error_dict(result)

    return _is_error_object(result)


__all__ = [
    "result_is_error",
    "_is_error_string",
    "_is_error_dict",
    "_is_error_object",
]
