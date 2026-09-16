# agents/orchestrator/handlers/command/errors.py

"""
Messages d'erreur standardisés du handler COMMAND.
"""

from __future__ import annotations


# ---------------------------------------------------------------------------
# ERROR TYPES
# ---------------------------------------------------------------------------

ERROR_TYPE_MISSING_TOOL: str = "missing_tool"
ERROR_TYPE_MISSING_REQUIRED: str = "missing_required"
ERROR_TYPE_TOOL_NOT_FOUND: str = "tool_not_found"
ERROR_TYPE_TOOL_NOT_CALLABLE: str = "tool_not_callable"
ERROR_TYPE_EXECUTION: str = "command_execution_error"


# ---------------------------------------------------------------------------
# ERROR MESSAGES
# ---------------------------------------------------------------------------

ERROR_MISSING_TOOL: str = (
    "Missing 'tool' in step"
)

ERROR_MISSING_REQUIRED_TEMPLATE: str = (
    "Missing required arguments: {missing}"
)

ERROR_TOOL_NOT_FOUND_TEMPLATE: str = (
    "Tool not found: {tool_name}"
)

ERROR_TOOL_NOT_CALLABLE_TEMPLATE: str = (
    "Tool '{tool_name}' has no callable run method"
)
