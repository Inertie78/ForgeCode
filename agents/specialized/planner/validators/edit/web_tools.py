# agents/specialized/planner/validators/edit/web_tools.py

"""
Validators pour les outils web.

Outils :
    - search_web
    - scrape_url
"""

from __future__ import annotations

from typing import Any


# ---------------------------------------------------------------------------
# PUBLIC API
# ---------------------------------------------------------------------------

def validate_search_web(
    step: dict[str, Any],
) -> dict[str, Any]:
    """Valide un step search_web."""
    return {
        "type": "edit",
        "tool": "search_web",
        "query": step.get("query", ""),
    }


def validate_scrape_url(
    step: dict[str, Any],
) -> dict[str, Any]:
    """Valide un step scrape_url."""
    return {
        "type": "edit",
        "tool": "scrape_url",
        "url": step.get("url", ""),
    }
