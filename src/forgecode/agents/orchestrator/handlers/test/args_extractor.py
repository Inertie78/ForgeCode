# agents/orchestrator/handlers/test/args_extractor.py

"""
Extraction des arguments du step TEST.

Responsabilité unique : transformer un step en kwargs
pour l'appel au tool.
"""

from __future__ import annotations

from typing import Any

from .constants import DIRECT_ARG_KEYS


# ---------------------------------------------------------------------------
# PUBLIC API
# ---------------------------------------------------------------------------

def extract_test_args(
    step: dict[str, Any],
) -> dict[str, Any]:
    """
    Extrait les arguments d'un step TEST.

    Supporte deux formats :
        1. step["args"] = {...}
        2. step = {"path": ".", "timeout": 120, ...}

    Args:
        step: Step brut

    Returns:
        Dict d'arguments pour le tool

    Examples:
        >>> extract_test_args({"args": {"path": "."}})
        {'path': '.'}

        >>> extract_test_args({"path": ".", "timeout": 120})
        {'path': '.', 'timeout': 120}
    """
    kwargs = _extract_from_args_key(step)
    _merge_direct_keys(step, kwargs)
    return kwargs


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


def _merge_direct_keys(
    step: dict[str, Any],
    kwargs: dict[str, Any],
) -> None:
    """Fusionne les clés directes du step."""
    for key in DIRECT_ARG_KEYS:
        if key in step and key not in kwargs:
            kwargs[key] = step[key]
