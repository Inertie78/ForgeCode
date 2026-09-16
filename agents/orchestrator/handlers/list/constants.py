# agents/orchestrator/handlers/list/constants.py

"""
Constantes partagées pour le handler LIST.
"""

from __future__ import annotations


# ---------------------------------------------------------------------------
# DEFAULTS
# ---------------------------------------------------------------------------

DEFAULT_PATH: str = "."
DEFAULT_MAX_DEPTH: int = 4
DEFAULT_INCLUDE_DIRS: bool = False


# ---------------------------------------------------------------------------
# TOOL
# ---------------------------------------------------------------------------

LIST_TOOL_NAME: str = "list_files"


# ---------------------------------------------------------------------------
# META
# ---------------------------------------------------------------------------

META_TIMELINE_KEY: str = "timeline"


# ---------------------------------------------------------------------------
# TIMELINE MESSAGES
# ---------------------------------------------------------------------------

TIMELINE_FILES_LISTED_TEMPLATE: str = (
    "[ListFiles] Listed files in: {path}"
)


# ---------------------------------------------------------------------------
# ERROR MESSAGES
# ---------------------------------------------------------------------------

ERROR_TOOLS_UNAVAILABLE: str = (
    "Orchestrator tools unavailable"
)

ERROR_TOOL_NOT_FOUND: str = (
    "Tool 'list_files' not found"
)


# ---------------------------------------------------------------------------
# FORMATTING
# ---------------------------------------------------------------------------

FILE_PREFIX: str = "  📄 "
FILES_HEADER_TEMPLATE: str = (
    "Files in {path}:\n{formatted}"
)
