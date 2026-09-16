# agents/orchestrator/handlers/search/constants.py

"""
Constantes partagées pour le handler SEARCH.

Ce module centralise les valeurs par défaut et les clés
utilisées par les autres modules du handler.
"""

from __future__ import annotations


# ---------------------------------------------------------------------------
# DEFAULTS
# ---------------------------------------------------------------------------

DEFAULT_PATH: str = "."
DEFAULT_REGEX: bool = False
DEFAULT_MAX_RESULTS: int = 50


# ---------------------------------------------------------------------------
# STEP KEYS
# ---------------------------------------------------------------------------

# Clés acceptées pour la query (par ordre de priorité)
QUERY_KEYS: tuple[str, ...] = (
    "query",
    "pattern",
    "text",
)


# ---------------------------------------------------------------------------
# TIMELINE
# ---------------------------------------------------------------------------

TIMELINE_KEY: str = "timeline"


# ---------------------------------------------------------------------------
# TOOL NAME
# ---------------------------------------------------------------------------

SEARCH_TOOL_NAME: str = "search_in_files"


# ---------------------------------------------------------------------------
# ERROR MESSAGES
# ---------------------------------------------------------------------------

ERROR_MISSING_QUERY: str = (
    "Missing 'query' or 'pattern' in SEARCH step."
)

ERROR_TOOLS_UNAVAILABLE: str = (
    "Orchestrator tools unavailable"
)

ERROR_TOOL_NOT_FOUND: str = (
    "Tool 'search_in_files' not found"
)
