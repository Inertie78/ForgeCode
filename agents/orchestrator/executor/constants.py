# agents/orchestrator/executor/constants.py

"""
Constantes partagées pour l'executor.
"""

from __future__ import annotations


# ---------------------------------------------------------------------------
# META
# ---------------------------------------------------------------------------

META_TIMELINE_KEY: str = "timeline"
META_TOOLS_USED_KEY: str = "tools_used"
META_LAST_TOOL_KEY: str = "last_tool"
META_LAST_ERROR_KEY: str = "last_error"
META_ROLLBACK_KEY: str = "rollback"
META_ERRORS_DETECTED_KEY: str = "errors_detected"
META_RETRY_COUNT_KEY: str = "retry_count"
META_DEBUG_RESULT_KEY: str = "debug_result"
META_DEBUGGER_INVOKED_KEY: str = "debugger_invoked"
META_DEBUGGER_FIX_APPLIED_KEY: str = "debugger_fix_applied"
META_REVIEW_RESULT_KEY: str = "review_result"
META_TEST_FAILED_KEY: str = "test_failed"
META_TEST_RESULT_KEY: str = "test_result"
META_EDIT_FAILED_KEY: str = "edit_failed"
META_EDIT_RESULT_KEY: str = "edit_result"
META_MAX_RETRIES_KEY: str = "max_retries"
META_FIX_APPLIED_AND_SKIPPED_KEY: str = "fix_applied_and_skipped"
META_FIX_APPLIED_AND_VERIFIED_KEY: str = "fix_applied_and_verified"
META_FIX_VERIFICATION_FAILED_KEY: str = "fix_verification_failed"

# ---------------------------------------------------------------------------
# DEFAULTS
# ---------------------------------------------------------------------------

DEFAULT_MAX_RETRIES: int = 1
DEFAULT_WORKSPACE_ROOT: str = "workspace"


# ---------------------------------------------------------------------------
# ERROR TYPES
# ---------------------------------------------------------------------------

ERROR_TYPE_INVALID_PLAN: str = "invalid_plan"
ERROR_TYPE_INVALID_STEPS: str = "invalid_steps"
ERROR_TYPE_INVALID_STEP: str = "invalid_step"
ERROR_TYPE_EXECUTOR_EXCEPTION: str = "executor_exception"
ERROR_TYPE_EDIT_FAILED: str = "edit_failed"


# ---------------------------------------------------------------------------
# EXECUTION ERROR TYPES
# ---------------------------------------------------------------------------

EXECUTION_ERROR_TYPES: frozenset[str] = frozenset({
    "executor_exception",
    "tool_unavailable",
    "tools_unavailable",
    "orchestrator_unavailable",
    "invalid_step",
    "invalid_ast",
    "handler_exception",
    "ast_tool_exception",
    "edit_handler_exception",
    "patch_handler_exception",
    "patch_application_failed",
    "patch_generation_failed",
    "patch_validation_failed",
    "test_tool_exception",
})


# ---------------------------------------------------------------------------
# EDIT TOOLS
# ---------------------------------------------------------------------------

EDIT_TOOLS: frozenset[str] = frozenset({
    "write_file",
    "append_file",
    "delete_file",
    "create_directory",
    "generate_patch_from_instructions",
    "apply_patch",
    "edit_file",
    "ast_edit",
})


EDIT_STEP_TYPES: frozenset[str] = frozenset({
    "edit",
    "ast_edit",
})

# Steps dont le CONTRAT exige metadata["patch"] après dispatch.
#
# Seul "review" est concerné : c'est le step qui consomme le patch
# (via _pre_generate_patch, le handler review, ou patch_recovery).
#
# "edit" et "ast_edit" NE SONT PAS inclus :
#   - ast_edit ne touche jamais ctx.metadata (vérifié)
#   - edit alimente metadata["patch"] en amont du review, mais
#     l'absence de patch après edit est gérée par handle_edit_outcome
#     (retry_loop.py) → warning redondant et trompeur ici.
#
# Objectif : éliminer le faux positif "patch LOST after dispatch"
# sur list/read/write_file/finish/analysis/test/ast_edit.
PATCH_PRODUCING_STEP_TYPES: frozenset[str] = frozenset({
    "review",
})

# ---------------------------------------------------------------------------
# STATUS
# ---------------------------------------------------------------------------

STATUS_PASS: str = "PASS"
STATUS_FAIL: str = "FAIL"
STATUS_NO_TESTS: str = "NO_TESTS"
