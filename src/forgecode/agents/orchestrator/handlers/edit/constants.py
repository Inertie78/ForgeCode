# agents/orchestrator/handlers/edit/constants.py

"""
Constantes partagées pour le handler EDIT.
"""

from __future__ import annotations


# ---------------------------------------------------------------------------
# META
# ---------------------------------------------------------------------------

META_TIMELINE_KEY: str = "timeline"


# ---------------------------------------------------------------------------
# STEP KEYS
# ---------------------------------------------------------------------------

# STEP KEYS
TOOL_KEY: str = "tool"
PATH_KEY: str = "path"
CONTENT_KEY: str = "content"
NEW_CONTENT_KEY: str = "new_content"
INSTRUCTIONS_KEY: str = "instructions"
SYMBOL_KEY: str = "symbol"
QUERY_KEY: str = "query"
URL_KEY: str = "url"
SOURCE_KEY: str = "source"
TARGET_KEY: str = "target"
LANGUAGE_KEY: str = "language"
MAX_RANK_KEY: str = "max_rank"
NORMALIZE_KEY: str = "normalize"

# ---------------------------------------------------------------------------
# ERROR MESSAGES
# ---------------------------------------------------------------------------

ERROR_NO_TOOL: str = "Missing 'tool' in step"

ERROR_MISSING_PATH_TEMPLATE: str = (
    "Missing 'path' for {tool_name}"
)

ERROR_MISSING_CONTENT_TEMPLATE: str = (
    "Missing 'content' for {tool_name}"
)

ERROR_MISSING_NEW_CONTENT_TEMPLATE: str = (
    "Missing 'new_content' for {tool_name}"
)

ERROR_MISSING_INSTRUCTIONS_TEMPLATE: str = (
    "Missing 'instructions' for {tool_name}"
)

ERROR_MISSING_SYMBOL_TEMPLATE: str = (
    "Missing 'symbol' for {tool_name}"
)

ERROR_MISSING_QUERY_TEMPLATE: str = (
    "Missing 'query' for {tool_name}"
)

ERROR_MISSING_URL_TEMPLATE: str = (
    "Missing 'url' for {tool_name}"
)

ERROR_MISSING_SOURCE_TEMPLATE: str = (
    "Missing 'source' for {tool_name}"
)

ERROR_MISSING_TARGET_TEMPLATE: str = (
    "Missing 'target' for {tool_name}"
)

ERROR_TOOLS_UNAVAILABLE: str = (
    "Orchestrator tools unavailable"
)

ERROR_TOOL_NOT_FOUND_TEMPLATE: str = (
    "Tool '{tool_name}' not found"
)

ERROR_UNKNOWN_TOOL_TEMPLATE: str = (
    "Unknown edit tool: {tool_name}"
)


# ---------------------------------------------------------------------------
# TIMELINE MESSAGES
# ---------------------------------------------------------------------------

TIMELINE_DELETE_FILE_TEMPLATE: str = (
    "[DeleteFile] Deleted file: {path}"
)

TIMELINE_CREATE_DIR_TEMPLATE: str = (
    "[CreateDirectory] Created directory: {path}"
)

TIMELINE_WRITE_FILE_TEMPLATE: str = (
    "[WriteFile] File written: {path}"
)

TIMELINE_PATCH_GEN_TEMPLATE: str = (
    "[PatchGenerate] Generated patch for: {path}"
)

TIMELINE_EDIT_FILE_TEMPLATE: str = (
    "[EditFile] File edited: {path}"
)

TIMELINE_APPEND_FILE_TEMPLATE: str = (
    "[AppendFile] Content appended to: {path}"
)

TIMELINE_SUMMARIZE_TEMPLATE: str = (
    "[SummarizeProject] Project summarized: {path}"
)

TIMELINE_SEARCH_WEB_TEMPLATE: str = (
    "[SearchWeb] Web search: {query}"
)

TIMELINE_SCRAPE_URL_TEMPLATE: str = (
    "[ScrapeUrl] Scraped: {url}"
)

TIMELINE_ANALYZE_DEPS_TEMPLATE: str = (
    "[AnalyzeDependencies] Dependencies analyzed: {path}"
)

TIMELINE_GEN_ARCH_TEMPLATE: str = (
    "[GenerateArchitecture] Architecture generated: {path}"
)

TIMELINE_FIND_SYMBOL_TEMPLATE: str = (
    "[FindSymbol] Symbol '{symbol}' found in: {path}"
)

TIMELINE_FILE_EXISTS_TEMPLATE: str = (
    "[FileExists] Checked: {path}"
)

TIMELINE_GIT_STATUS_TEMPLATE: str = (
    "[GitStatus] Status for: {path}"
)

TIMELINE_GIT_DIFF_TEMPLATE: str = (
    "[GitDiff] Diff for: {path}"
)

TIMELINE_EXTRACT_TO_FILE_TEMPLATE: str = (
    "[ExtractToFile] Extracted from {source} to {target}"
)

TIMELINE_AUTO_REFACTOR_TEMPLATE: str = (
    "[AutoRefactor] Refactored {path} (max_rank={max_rank})"
)

# ---------------------------------------------------------------------------
# KNOWN TOOLS (pour le message d'erreur "unknown")
# ---------------------------------------------------------------------------

KNOWN_EDIT_TOOLS: tuple[str, ...] = (
    "write_file",
    "edit_file",
    "append_file",
    "generate_patch_from_instructions",
    "extract_to_file",
    "auto_refactor",
    "create_directory",
    "delete_file",
    "summarize_project",
    "analyze_dependencies",
    "generate_architecture",
    "find_symbol",
    "file_exists",
    "search_web",
    "scrape_url",
    "git_status",
    "git_diff",
)
