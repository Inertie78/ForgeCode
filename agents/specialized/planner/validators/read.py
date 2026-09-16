# agents/specialized/planner/validators/read.py

"""
Validator pour les steps de lecture.

Responsabilité unique : normaliser un step de type 'read'.
"""

from __future__ import annotations

from typing import Any

from ..constants import DEFAULT_PATH


# ---------------------------------------------------------------------------
# PUBLIC API
# ---------------------------------------------------------------------------

def validate_read(
    step: dict[str, Any],
    allowed_paths: list[str],
    logger: Any,
) -> dict[str, Any]:
    """
    Normalise un step read.

    FORCE un path :
        - si absent, utilise le premier allowed_path
        - si aucun allowed_path, utilise '.'

    Args:
        step: Step à normaliser
        allowed_paths: Liste des chemins autorisés
        logger: Logger pour debug

    Returns:
        Step normalisé
    """
    path = _resolve_read_path(step.get("path"), allowed_paths, logger)
    path = _normalize_path(path)

    return {
        "type": "read",
        "tool": "read_file",
        "path": path,
        "skip_review": True,
    }


# ---------------------------------------------------------------------------
# HELPERS
# ---------------------------------------------------------------------------

def _resolve_read_path(
    path: Any,
    allowed_paths: list[str],
    logger: Any,
) -> str:
    """Résout le path de lecture."""
    if path:
        return str(path)

    if allowed_paths:
        resolved = allowed_paths[0]
        logger.warning(
            "⚠️ [VALIDATE_PLAN] READ missing path, "
            "using first allowed: %s",
            resolved,
        )
        return resolved

    logger.warning(
        "⚠️ [VALIDATE_PLAN] READ missing path "
        "and no allowed, using '.'"
    )
    return DEFAULT_PATH


def _normalize_path(path: str) -> str:
    """Normalise un chemin (retire les préfixes workspace)."""
    if path.startswith("workspace/"):
        path = path[10:]

    elif path.startswith("./workspace/"):
        path = path[12:]

    if path.startswith("/"):
        path = path[1:]

    return path
