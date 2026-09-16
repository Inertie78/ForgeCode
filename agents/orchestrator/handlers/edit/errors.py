# agents/orchestrator/handlers/edit/errors.py

"""
Messages d'erreur standardisés du handler EDIT.
"""

from __future__ import annotations


# ---------------------------------------------------------------------------
# ERROR TYPES
# ---------------------------------------------------------------------------

ERROR_TYPE_MISSING_TOOL: str = "missing_tool"
ERROR_TYPE_MISSING_ARG: str = "missing_argument"
ERROR_TYPE_TOOLS_UNAVAILABLE: str = "tools_unavailable"
ERROR_TYPE_TOOL_NOT_FOUND: str = "tool_not_found"
ERROR_TYPE_UNKNOWN_TOOL: str = "unknown_tool"
ERROR_TYPE_EXECUTION: str = "edit_execution_error"
