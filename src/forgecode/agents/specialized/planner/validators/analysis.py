# agents/specialized/planner/validators/analysis.py

"""
Validator pour les steps d'analyse.

Responsabilité unique : normaliser un step de type 'analysis'.
"""

from __future__ import annotations

from typing import Any

from ..constants import DEFAULT_ANALYSIS_CONTENT


# ---------------------------------------------------------------------------
# PUBLIC API
# ---------------------------------------------------------------------------

def validate_analysis(
    step: dict[str, Any],
) -> dict[str, Any]:
    """
    Normalise un step d'analyse.

    Args:
        step: Step à normaliser

    Returns:
        Step normalisé
    """
    content = _normalize_content(step.get("content"))

    return {
        "type": "analysis",
        "content": content,
    }


# ---------------------------------------------------------------------------
# HELPERS
# ---------------------------------------------------------------------------

def _normalize_content(content: Any) -> str:
    """Normalise le contenu d'analyse."""
    if content is None:
        return DEFAULT_ANALYSIS_CONTENT

    if not isinstance(content, str):
        content = str(content)

    content = content.strip()

    if not content:
        return DEFAULT_ANALYSIS_CONTENT

    return content
