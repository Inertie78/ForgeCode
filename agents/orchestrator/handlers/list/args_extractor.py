# agents/orchestrator/handlers/list/args_extractor.py

"""
Extraction des arguments du step LIST.

Responsabilité unique : valider et extraire les paramètres.
"""

from __future__ import annotations

from typing import Any, TypedDict

from .constants import (
    DEFAULT_INCLUDE_DIRS,
    DEFAULT_MAX_DEPTH,
    DEFAULT_PATH,
)


# ---------------------------------------------------------------------------
# TYPES
# ---------------------------------------------------------------------------

class ListArgs(TypedDict):
    """Arguments typés pour list_files."""
    path: str
    max_depth: int
    include_dirs: bool


# ---------------------------------------------------------------------------
# PUBLIC API
# ---------------------------------------------------------------------------

def extract_list_args(
    step: dict[str, Any],
) -> ListArgs:
    """
    Extrait les arguments d'un step LIST.

    Args:
        step: Step brut

    Returns:
        ListArgs avec valeurs par défaut

    Examples:
        >>> extract_list_args({"path": "/tmp"})
        {'path': '/tmp', 'max_depth': 4, 'include_dirs': False}

        >>> extract_list_args({})
        {'path': '.', 'max_depth': 4, 'include_dirs': False}
    """
    return {
        "path": _extract_path(step),
        "max_depth": _extract_max_depth(step),
        "include_dirs": _extract_include_dirs(step),
    }


# ---------------------------------------------------------------------------
# HELPERS
# ---------------------------------------------------------------------------

def _extract_path(step: dict[str, Any]) -> str:
    """Extrait le path (avec default)."""
    path = step.get("path", DEFAULT_PATH)

    if not isinstance(path, str):
        return DEFAULT_PATH

    return path


def _extract_max_depth(step: dict[str, Any]) -> int:
    """Extrait max_depth (avec default)."""
    max_depth = step.get("max_depth", DEFAULT_MAX_DEPTH)

    if not isinstance(max_depth, int):
        return DEFAULT_MAX_DEPTH

    return max_depth


def _extract_include_dirs(step: dict[str, Any]) -> bool:
    """Extrait include_dirs (avec default)."""
    include_dirs = step.get(
        "include_dirs",
        DEFAULT_INCLUDE_DIRS,
    )

    return bool(include_dirs)
