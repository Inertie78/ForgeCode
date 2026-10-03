# agents/specialized/planner/validators/search.py

"""
Validator pour les steps de recherche.

Responsabilité unique : normaliser un step de type 'search'.
"""

from __future__ import annotations

from typing import Any

from ..constants import (
    DEFAULT_MAX_RESULTS,
    DEFAULT_PATH,
)
from .path_resolver import resolve_path


# ---------------------------------------------------------------------------
# PUBLIC API
# ---------------------------------------------------------------------------

def validate_search(
    step: dict[str, Any],
    allowed_paths: list[str],
    logger: Any,
) -> dict[str, Any]:
    """
    Normalise un step search.

    Args:
        step: Step à normaliser
        allowed_paths: Liste des chemins autorisés
        logger: Logger pour debug

    Returns:
        Step normalisé
    """
    path = resolve_path(
        step.get("path"),
        allowed_paths,
        logger,
        "search",
    )

    query = _extract_query(step)
    regex = step.get("regex", False)
    max_results = step.get("max_results", DEFAULT_MAX_RESULTS)

    return {
        "type": "search",
        "tool": "search_in_files",
        "path": path,
        "query": query,
        "regex": regex,
        "max_results": max_results,
    }


# ---------------------------------------------------------------------------
# HELPERS
# ---------------------------------------------------------------------------

def _extract_query(step: dict[str, Any]) -> str:
    """Extrait la query du step."""
    query = (
        step.get("query")
        or step.get("pattern")
        or step.get("text")
        or ""
    )

    if not query:
        return DEFAULT_PATH

    return query
