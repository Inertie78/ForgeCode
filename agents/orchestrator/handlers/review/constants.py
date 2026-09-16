# agents/orchestrator/handlers/review/constants.py

"""
Constantes partagées pour le handler REVIEW.
"""

from __future__ import annotations


# ---------------------------------------------------------------------------
# AGENT
# ---------------------------------------------------------------------------

AGENT_NAME: str = "reviewer"
FACTORY_METHOD: str = "create_reviewer"


# ---------------------------------------------------------------------------
# META
# ---------------------------------------------------------------------------

META_TIMELINE_KEY: str = "timeline"
META_REVIEW_KEY: str = "review"


# ---------------------------------------------------------------------------
# CTX
# ---------------------------------------------------------------------------

CTX_LAST_PATCH_KEY: str = "last_patch"
CTX_PATCH_DIFF_KEY: str = "patch_diff"
CTX_PATCH_KEY: str = "patch"
CTX_DIFF_KEY: str = "diff"
CTX_REVIEWER_VERDICT_KEY: str = "reviewer_verdict"


# ---------------------------------------------------------------------------
# TIMELINE MESSAGES
# ---------------------------------------------------------------------------

TIMELINE_REVIEWER_EXECUTED: str = (
    "[Review] ReviewerAgent executed"
)
