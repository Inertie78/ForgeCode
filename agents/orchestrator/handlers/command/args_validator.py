# agents/orchestrator/handlers/command/args_validator.py

"""
Validation des arguments requis.

Responsabilité unique : vérifier que les arguments requis
sont présents.
"""

from __future__ import annotations

from typing import Any

from .constants import TOOL_CONFIGS


# ---------------------------------------------------------------------------
# PUBLIC API
# ---------------------------------------------------------------------------

def validate_required_args(
    tool_name: str,
    args: dict[str, Any],
) -> str | None:
    """
    Vérifie que les arguments requis sont présents.

    Args:
        tool_name: Nom de l'outil
        args: Arguments configurés

    Returns:
        Message d'erreur si manquant, None sinon

    Examples:
        >>> validate_required_args("run_command", {"command": "ls"})
        None

        >>> validate_required_args("run_command", {})
        "Missing required arguments: command"
    """
    required = _get_required_keys(tool_name)

    if not required:
        return None

    missing = _find_missing(required, args)

    if not missing:
        return None

    return _format_missing_error(missing)


# ---------------------------------------------------------------------------
# HELPERS
# ---------------------------------------------------------------------------

def _get_required_keys(
    tool_name: str,
) -> list[str]:
    """Récupère la liste des arguments requis."""
    config = TOOL_CONFIGS.get(tool_name, {})
    return config.get("required", [])


def _find_missing(
    required: list[str],
    args: dict[str, Any],
) -> list[str]:
    """Trouve les arguments manquants."""
    return [
        key
        for key in required
        if key not in args or args[key] is None
    ]


def _format_missing_error(
    missing: list[str],
) -> str:
    """Formate le message d'erreur."""
    missing_str = ", ".join(missing)
    return f"Missing required arguments: {missing_str}"
