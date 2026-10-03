# agents/orchestrator/handlers/command/args_configurator.py

"""
Configuration des arguments selon le type d'outil.

Responsabilité unique : appliquer les defaults et filtrer
les arguments autorisés pour un outil donné.
"""

from __future__ import annotations

from typing import Any

from .constants import TOOL_CONFIGS


# ---------------------------------------------------------------------------
# PUBLIC API
# ---------------------------------------------------------------------------

def configure_args(
    tool_name: str,
    step: dict[str, Any],
    args: dict[str, Any],
) -> dict[str, Any]:
    """
    Configure les arguments selon la config du tool.

    Étapes :
        1. Appliquer les defaults manquants
        2. Filtrer les arguments non autorisés

    Args:
        tool_name: Nom de l'outil
        step: Step original (pour chercher les valeurs)
        args: Arguments extraits

    Returns:
        Arguments configurés

    Examples:
        >>> configure_args("run_command", {}, {"command": "ls"})
        {'command': 'ls', 'timeout': 30, 'max_output': 8000}
    """
    config = _get_tool_config(tool_name)

    _apply_defaults(config, step, args)
    args = _filter_allowed(config, args)

    return args


# ---------------------------------------------------------------------------
# HELPERS
# ---------------------------------------------------------------------------

def _get_tool_config(
    tool_name: str,
) -> dict[str, Any]:
    """Récupère la config d'un tool (ou dict vide)."""
    return TOOL_CONFIGS.get(tool_name, {})


def _apply_defaults(
    config: dict[str, Any],
    step: dict[str, Any],
    args: dict[str, Any],
) -> None:
    """
    Applique les valeurs par défaut.

    Cherche dans le step d'abord, puis utilise le default.
    """
    defaults = config.get("defaults", {})

    for key, default_value in defaults.items():
        if key not in args:
            args[key] = step.get(key, default_value)


def _filter_allowed(
    config: dict[str, Any],
    args: dict[str, Any],
) -> dict[str, Any]:
    """
    Filtre les arguments non autorisés.

    Si 'allowed' n'est pas défini, tous les args sont gardés.
    """
    allowed = config.get("allowed", [])

    if not allowed:
        return args

    return {
        k: v
        for k, v in args.items()
        if k in allowed
    }
