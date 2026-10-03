# agents/orchestrator/handlers/test/errors.py

"""
Messages d'erreur standardisés du handler TEST.
"""

from __future__ import annotations


# ---------------------------------------------------------------------------
# ERROR TYPES
# ---------------------------------------------------------------------------

ERROR_TYPE_ORCH_UNAVAILABLE: str = "orchestrator_unavailable"
ERROR_TYPE_TOOLS_UNAVAILABLE: str = "tools_unavailable"
ERROR_TYPE_TOOL_UNAVAILABLE: str = "tool_unavailable"
ERROR_TYPE_TOOL_EXCEPTION: str = "test_tool_exception"


# ---------------------------------------------------------------------------
# ERROR MESSAGES
# ---------------------------------------------------------------------------

ERROR_ORCH_UNAVAILABLE: str = (
    "Orchestrator is unavailable"
)

ERROR_TOOLS_UNAVAILABLE: str = (
    "Orchestrator tools are unavailable"
)

ERROR_TOOL_NOT_FOUND_TEMPLATE: str = (
    "Tool '{tool_name}' not found"
)
