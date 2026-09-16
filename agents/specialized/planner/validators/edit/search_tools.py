# agents/specialized/planner/validators/edit/search_tools.py

"""
Validators pour les outils de recherche.

Outils :
    - search_in_files (redirige vers type='search')
"""

from __future__ import annotations

from typing import Any

from ...constants import (
    DEFAULT_MAX_RESULTS,
    DEFAULT_PATH,
)


# ---------------------------------------------------------------------------
# PUBLIC API
# ---------------------------------------------------------------------------

def validate_search_in_files(
    step: dict[str, Any],
    path: str | None,
) -> dict[str, Any]:
    """
    Valide un step search_in_files.

    Redirige vers type='search' (pas 'edit').
    """
    query = _extract_query(step)

    return {
        "type": "search",
        "tool": "search_in_files",
        "path": path or DEFAULT_PATH,
        "query": query,
        "regex": step.get("regex", False),
        "max_results": step.get("max_results", DEFAULT_MAX_RESULTS),
    }


# ---------------------------------------------------------------------------
# HELPERS
# ---------------------------------------------------------------------------

def _extract_query(step: dict[str, Any]) -> str:
    """Extrait la query du step."""
    return (
        step.get("query")
        or step.get("pattern")
        or step.get("text")
        or ""
    )
