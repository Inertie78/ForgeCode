# agents/orchestrator/handlers/patch/constants.py

"""
Constantes partagées pour le handler PATCH.
"""

from __future__ import annotations


# ---------------------------------------------------------------------------
# STEP KEYS
# ---------------------------------------------------------------------------

PATH_KEY: str = "path"
INSTRUCTIONS_KEY: str = "instructions"


# ---------------------------------------------------------------------------
# AGENT
# ---------------------------------------------------------------------------

AGENT_NAME: str = "reviewer_strict"
FACTORY_METHOD: str = "create_reviewer_strict"


# ---------------------------------------------------------------------------
# META
# ---------------------------------------------------------------------------

META_TIMELINE_KEY: str = "timeline"
META_PATCHES_KEY: str = "patches"
META_REVIEWS_KEY: str = "reviews"
META_PATCH_DIFF_KEY: str = "patch_diff"


# ---------------------------------------------------------------------------
# CTX
# ---------------------------------------------------------------------------

CTX_LAST_PATCH_KEY: str = "last_patch"
CTX_PATCH_DIFF_KEY: str = "patch_diff"


# ---------------------------------------------------------------------------
# TIMELINE MESSAGES
# ---------------------------------------------------------------------------

TIMELINE_NO_PATH: str = (
    "No path provided for patch step"
)

TIMELINE_INVALID_INSTRUCTIONS: str = (
    "Invalid or missing instructions"
)

TIMELINE_PIPELINE_CRASH_TEMPLATE: str = (
    "Pipeline crashed: {error}"
)


# ---------------------------------------------------------------------------
# ERROR MESSAGES
# ---------------------------------------------------------------------------

ERROR_NO_PATH: str = "No path provided"
ERROR_NO_INSTRUCTIONS: str = "No valid instructions provided"
ERROR_PIPELINE_FAILED: str = "Pipeline execution failed"
