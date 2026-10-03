# agents/specialized/planner/validators/path_resolver.py

"""
Résolution et validation de chemins.

Responsabilité unique : valider un chemin et utiliser
le premier chemin autorisé en fallback.
"""

from __future__ import annotations

from typing import Any


# ---------------------------------------------------------------------------
# PUBLIC API
# ---------------------------------------------------------------------------

def resolve_path(
    path: Any,
    allowed_paths: list[str],
    logger: Any,
    step_type: str,
) -> Any:
    """
    Valide un chemin et utilise le premier chemin autorisé
    en fallback.

    Args:
        path: Chemin à valider
        allowed_paths: Liste des chemins autorisés
        logger: Logger pour debug
        step_type: Type de step (pour log)

    Returns:
        Chemin validé (ou fallback)
    """
    if not allowed_paths:
        return path

    if path in allowed_paths:
        return path

    logger.debug(
        "🔧 [VALIDATE_PLAN] Invalid %s path '%s', correcting...",
        step_type.upper(),
        path,
    )

    return allowed_paths[0] if allowed_paths else path
