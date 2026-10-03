# agents/orchestrator/handlers/search/args_extractor.py

"""
Extraction et validation des arguments de recherche.
"""

from __future__ import annotations

from typing import Any, TypedDict

from .constants import (
    DEFAULT_MAX_RESULTS,
    DEFAULT_PATH,
    DEFAULT_REGEX,
    ERROR_MISSING_QUERY,
    QUERY_KEYS,
)
from .error_builder import build_error_json


# ---------------------------------------------------------------------------
# TYPES
# ---------------------------------------------------------------------------

class SearchArgs(TypedDict):
    """Arguments typés pour la recherche."""
    path: str
    query: str
    regex: bool
    max_results: int


# ---------------------------------------------------------------------------
# PUBLIC API
# ---------------------------------------------------------------------------

def extract_search_args(
    step: dict[str, Any],
) -> SearchArgs | str:
    """
    Extrait les arguments de recherche depuis un step.

    Args:
        step: Step brut contenant les paramètres de recherche

    Returns:
        - SearchArgs si valide
        - str (JSON d'erreur) si invalide

    Examples:
        >>> extract_search_args({"query": "hello"})
        {'path': '.', 'query': 'hello', 'regex': False, 'max_results': 50}

        >>> extract_search_args({})
        '{"error": "Missing \\'query\\' or \\'pattern\\' in SEARCH step."}'
    """
    query = _find_query(step)

    if not query:
        return build_error_json(ERROR_MISSING_QUERY)

    return {
        "path": step.get("path", DEFAULT_PATH),
        "query": query,
        "regex": step.get("regex", DEFAULT_REGEX),
        "max_results": step.get(
            "max_results",
            DEFAULT_MAX_RESULTS,
        ),
    }


# ---------------------------------------------------------------------------
# HELPERS
# ---------------------------------------------------------------------------

def _find_query(step: dict[str, Any]) -> str:
    """
    Cherche une query dans le step en essayant plusieurs clés.
    """
    for key in QUERY_KEYS:
        value = step.get(key)
        if value:
            return value

    return ""
