# agents/specialized/planner/validators/list.py

"""
Validator pour les steps de listage.

Responsabilité unique : normaliser un step de type 'list'.
"""

from __future__ import annotations

from typing import Any

from ..constants import (
    DEFAULT_MAX_DEPTH,
    DEFAULT_PATH,
)


# ---------------------------------------------------------------------------
# PUBLIC API
# ---------------------------------------------------------------------------

def validate_list(
    step: dict[str, Any],
    allowed_paths: list[str],
    logger: Any,
) -> dict[str, Any]:
    """
    Normalise un step list.

    Args:
        step: Step à normaliser
        allowed_paths: Liste des chemins autorisés
        logger: Logger pour debug (non utilisé ici)

    Returns:
        Step normalisé
    """
    path = step.get("path", DEFAULT_PATH)

    if path is None:
        path = DEFAULT_PATH

    max_depth = step.get("max_depth", DEFAULT_MAX_DEPTH)
    include_dirs = step.get("include_dirs", False)

    return {
        "type": "list",
        "tool": "list_files",
        "path": path,
        "max_depth": max_depth,
        "include_dirs": include_dirs,
    }
