# agents/specialized/planner/validators/edit/path_normalizer.py

"""
Normalisation de chemins pour les steps d'édition.

Responsabilité unique : retirer les préfixes de chemin
(workspace/, ./workspace/, /).
"""

from __future__ import annotations

from typing import Any


# ---------------------------------------------------------------------------
# CONSTANTS
# ---------------------------------------------------------------------------

WORKSPACE_PREFIX: str = "workspace/"
WORKSPACE_DOT_PREFIX: str = "./workspace/"


# ---------------------------------------------------------------------------
# PUBLIC API
# ---------------------------------------------------------------------------

def normalize_edit_path(path: Any) -> Any:
    """
    Normalise un chemin d'édition.

    Retire les préfixes suivants :
        - "workspace/"
        - "./workspace/"
        - "/"

    Si le chemin n'est pas une string (None, int, etc.),
    il est retourné tel quel.

    Args:
        path: Chemin à normaliser (peut être n'importe quel type)

    Returns:
        Chemin normalisé (ou valeur d'origine si non-string)
    """
    if not path or not isinstance(path, str):
        return path

    if path.startswith(WORKSPACE_PREFIX):
        return path[len(WORKSPACE_PREFIX):]

    if path.startswith(WORKSPACE_DOT_PREFIX):
        return path[len(WORKSPACE_DOT_PREFIX):]

    if path.startswith("/"):
        return path[1:]

    return path
