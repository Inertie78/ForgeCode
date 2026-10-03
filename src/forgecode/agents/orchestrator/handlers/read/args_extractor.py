# agents/orchestrator/handlers/read/args_extractor.py

"""
Extraction du path depuis un step READ.

Responsabilité unique : valider et extraire le path.
"""

from __future__ import annotations

from typing import Any

from .constants import (
    ERROR_MISSING_PATH,
    PATH_KEY,
)
from .error_builder import build_error_json


# ---------------------------------------------------------------------------
# PUBLIC API
# ---------------------------------------------------------------------------

def extract_read_path(
    step: dict[str, Any],
) -> str | None:
    """
    Extrait le path depuis un step READ.

    Args:
        step: Step brut

    Returns:
        Le path (str) si valide, None sinon

    Examples:
        >>> extract_read_path({"path": "hello.py"})
        'hello.py'

        >>> extract_read_path({})
        None
    """
    path = step.get(PATH_KEY)

    if not path:
        return None

    if not isinstance(path, str):
        return None

    return path


def build_missing_path_error() -> str:
    """Retourne le JSON d'erreur pour un path manquant."""
    return build_error_json(ERROR_MISSING_PATH)
