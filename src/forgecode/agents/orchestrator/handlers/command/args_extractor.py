# agents/orchestrator/handlers/command/args_extractor.py

"""
Extraction des arguments du step COMMAND.

Responsabilité unique : transformer un step brut en
dictionnaire d'arguments (avant configuration).
"""

from __future__ import annotations

from typing import Any

from .constants import CONTROL_KEYS


# ---------------------------------------------------------------------------
# PUBLIC API
# ---------------------------------------------------------------------------

def extract_command_args(
    step: dict[str, Any],
) -> dict[str, Any]:
    """
    Extrait les arguments d'un step COMMAND.

    Deux formats supportés :
        1. Format explicite : step["args"] = {...}
        2. Format direct    : step = {"command": "...", ...}

    Args:
        step: Step brut

    Returns:
        Dict d'arguments extraits (sans les clés de contrôle)

    Examples:
        >>> extract_command_args({"args": {"command": "ls"}})
        {'command': 'ls'}

        >>> extract_command_args({"command": "ls", "timeout": 30})
        {'command': 'ls', 'timeout': 30}
    """
    # Priorité 1 : args explicite
    args = _extract_from_args_key(step)

    if args:
        return args

    # Priorité 2 : extraire du step
    return _extract_from_step(step)


# ---------------------------------------------------------------------------
# HELPERS
# ---------------------------------------------------------------------------

def _extract_from_args_key(
    step: dict[str, Any],
) -> dict[str, Any]:
    """Extrait depuis step["args"] s'il existe."""
    args = step.get("args", {})

    if not args:
        return {}

    return dict(args)


def _extract_from_step(
    step: dict[str, Any],
) -> dict[str, Any]:
    """
    Extrait les arguments depuis les clés directes du step,
    en excluant les clés de contrôle.
    """
    return {
        k: v
        for k, v in step.items()
        if k not in CONTROL_KEYS
    }
