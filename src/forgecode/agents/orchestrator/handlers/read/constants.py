# agents/orchestrator/handlers/read/constants.py

"""
Constantes partagées pour le handler READ.
"""

from __future__ import annotations


# ---------------------------------------------------------------------------
# STEP KEYS
# ---------------------------------------------------------------------------

PATH_KEY: str = "path"


# ---------------------------------------------------------------------------
# TOOL
# ---------------------------------------------------------------------------

READ_TOOL_NAME: str = "read_file"


# ---------------------------------------------------------------------------
# META
# ---------------------------------------------------------------------------

META_TIMELINE_KEY: str = "timeline"


# ---------------------------------------------------------------------------
# TIMELINE MESSAGES
# ---------------------------------------------------------------------------

TIMELINE_FILE_READ_TEMPLATE: str = (
    "[ReadFile] File read: {path}"
)


# ---------------------------------------------------------------------------
# ERROR MESSAGES
# ---------------------------------------------------------------------------

ERROR_MISSING_PATH: str = (
    "Missing 'path' in READ step."
)

ERROR_TOOLS_UNAVAILABLE: str = (
    "Orchestrator tools unavailable"
)

ERROR_TOOL_NOT_FOUND: str = (
    "Tool 'read_file' not found"
)
