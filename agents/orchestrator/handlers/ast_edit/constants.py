# agents/orchestrator/handlers/ast_edit/constants.py

"""
Constantes partagées pour le handler AST_EDIT.
"""

from __future__ import annotations


# ---------------------------------------------------------------------------
# DEFAULTS
# ---------------------------------------------------------------------------

DEFAULT_LANGUAGE: str = "python"
DEFAULT_OPERATION: str = ""


# ---------------------------------------------------------------------------
# OPERATIONS
# ---------------------------------------------------------------------------

OP_EXTRACT_FUNCTIONS: str = "extract_functions"
OP_FIND_SYMBOL: str = "find_symbol"
OP_CODE_MAPPER: str = "code_mapper"
OP_RENAME_SYMBOL: str = "rename_symbol"
OP_REPLACE_BODY: str = "replace_body"


# ---------------------------------------------------------------------------
# TOOL
# ---------------------------------------------------------------------------

AST_TOOL_NAME: str = "ast_edit"


# ---------------------------------------------------------------------------
# PATH
# ---------------------------------------------------------------------------

WORKSPACE_PREFIX: str = "workspace/"


# ---------------------------------------------------------------------------
# META
# ---------------------------------------------------------------------------

META_TIMELINE_KEY: str = "timeline"


# ---------------------------------------------------------------------------
# TIMELINE MESSAGES
# ---------------------------------------------------------------------------

TIMELINE_AST_EDIT_TEMPLATE: str = (
    "[ASTEdit] {operation} on {path}"
)


# ---------------------------------------------------------------------------
# ERROR MESSAGES
# ---------------------------------------------------------------------------

ERROR_MISSING_PATH: str = (
    "Missing 'path' in AST_EDIT step."
)

ERROR_TOOLS_UNAVAILABLE: str = (
    "Orchestrator tools unavailable"
)

ERROR_TOOL_NOT_FOUND: str = (
    "Tool 'ast_edit' not found"
)


# ---------------------------------------------------------------------------
# FORMATTING
# ---------------------------------------------------------------------------

FUNCTION_PREFIX: str = "  📌 "
CODEBASE_PREFIX: str = "  📁 "
