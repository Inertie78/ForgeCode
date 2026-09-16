# agents/specialized/planner/constants.py

"""
Constantes partagées pour le planner.
"""

from __future__ import annotations


# ---------------------------------------------------------------------------
# TOOL CATEGORIES
# ---------------------------------------------------------------------------

# Outils d'édition (déclenchent review)
EDIT_TOOLS: frozenset[str] = frozenset({
    "write_file",
    "ast_edit",
    "edit_file",
    "generate_patch_from_instructions",
    "apply_patch",
    "delete_file",
    "create_directory",
    "append_file",
})

# Outils web
WEB_TOOLS: frozenset[str] = frozenset({
    "search_web",
    "scrape_url",
})

# Outils git
GIT_TOOLS: frozenset[str] = frozenset({
    "git_status",
    "git_diff",
})

# Outils projet
PROJECT_TOOLS: frozenset[str] = frozenset({
    "summarize_project",
    "analyze_dependencies",
    "generate_architecture",
})

# Outils filesystem (path-only)
FILESYSTEM_TOOLS: frozenset[str] = frozenset({
    "delete_file",
    "create_directory",
})


# ---------------------------------------------------------------------------
# STEP TYPES
# ---------------------------------------------------------------------------

STEP_TYPE_ANALYSIS: str = "analysis"
STEP_TYPE_AST_EDIT: str = "ast_edit"
STEP_TYPE_EDIT: str = "edit"
STEP_TYPE_READ: str = "read"
STEP_TYPE_SEARCH: str = "search"
STEP_TYPE_LIST: str = "list"
STEP_TYPE_REVIEW: str = "review"
STEP_TYPE_TEST: str = "test"
STEP_TYPE_FINISH: str = "finish"
STEP_TYPE_EXECUTE: str = "execute"


# ---------------------------------------------------------------------------
# KEYWORDS
# ---------------------------------------------------------------------------

VALIDATION_KEYWORDS: tuple[str, ...] = (
    "test",
    "review",
    "result",
    "verification",
    "check",
    "validate",
)


# ---------------------------------------------------------------------------
# DEFAULTS
# ---------------------------------------------------------------------------

DEFAULT_PATH: str = "."
DEFAULT_LANGUAGE: str = "python"
DEFAULT_OPERATION: str = "replace_body"
DEFAULT_MAX_DEPTH: int = 4
DEFAULT_MAX_RESULTS: int = 50
DEFAULT_TIMEOUT: int = 30
DEFAULT_MAX_OUTPUT: int = 8000

DEFAULT_ANALYSIS_CONTENT: str = "No analysis provided"
DEFAULT_INSTRUCTIONS: str = "No instructions provided"
DEFAULT_APPEND_CONTENT: str = "Append content to file"
DEFAULT_NO_COMMAND: str = "echo 'No command provided'"


# ---------------------------------------------------------------------------
# PATH NORMALIZATION
# ---------------------------------------------------------------------------

WORKSPACE_PREFIX: str = "workspace/"
WORKSPACE_DOT_PREFIX: str = "./workspace/"
