# agents/orchestrator/executor/review/constants.py

"""
Constantes partagées pour le module review.

Fusion de :
    - handlers/review/constants.py
    - executor/constants.py (partie review)
"""

from __future__ import annotations


# ---------------------------------------------------------------------------
# AGENT
# ---------------------------------------------------------------------------

AGENT_NAME: str = "reviewer"
FACTORY_METHOD: str = "create_reviewer"


# ---------------------------------------------------------------------------
# META (clés unifiées)
# ---------------------------------------------------------------------------

META_TIMELINE_KEY: str = "timeline"
META_REVIEW_RESULT_KEY: str = "review_result"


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

TIMELINE_REVIEWER_EXECUTED: str = "[Review] ReviewerAgent executed"


# ---------------------------------------------------------------------------
# STEP TYPE
# ---------------------------------------------------------------------------

STEP_TYPE_REVIEW: str = "review"


__all__ = [
    "AGENT_NAME",
    "FACTORY_METHOD",
    "META_TIMELINE_KEY",
    "META_REVIEW_RESULT_KEY",
    "CTX_LAST_PATCH_KEY",
    "CTX_PATCH_DIFF_KEY",
    "CTX_PATCH_KEY",
    "CTX_DIFF_KEY",
    "CTX_REVIEWER_VERDICT_KEY",
    "TIMELINE_REVIEWER_EXECUTED",
    "STEP_TYPE_REVIEW",
]
