# agents/orchestrator/patch_pipeline/review.py

from __future__ import annotations

from typing import Any

from forgecode.core.logger import LoggerManager

from . import meta as meta_utils
from .constants import DEFAULT_MIN_SCORE

logger = LoggerManager.get_logger(__name__)


async def run_review(
    reviewer_strict: Any,
    ctx: Any,
    meta: dict[str, Any],
) -> dict[str, Any] | None:
    """
    Exécute la review strict sans auto-approbation.
    Le reviewer décide toujours.
    """
    ctx.metadata = ctx.metadata or {}
    ctx.metadata["last_tool"] = "apply_patch"
    ctx.metadata["tools_used"] = ["apply_patch", "ast_edit"]

    try:
        review = await reviewer_strict.run(ctx)
    except Exception as exc:
        logger.exception(
            "💥 [PatchPipeline] ReviewStrict crashed: %s",
            exc,
        )
        meta_utils.set_error(meta, str(exc), "ReviewStrict error")
        return None

    meta["reviews"].append(review)
    meta_utils.record(meta, "ReviewStrict executed")

    logger.info("🔍 [PatchPipeline] ReviewStrict executed")
    return review


def _parse_score(value: Any) -> float:
    """Convertit un score en float, 0.0 si invalide."""
    try:
        return float(value)
    except (TypeError, ValueError):
        return 0.0


def is_patch_accepted(
    review: Any,
    min_score: float | None = None,
) -> bool:
    """
    Détermine si la review accepte le patch.
    """
    if not isinstance(review, dict):
        return False

    # Champ 'approve' explicite (utilisé par ReviewerAgent)
    if review.get("approve") is True:
        return True

    score = _parse_score(review.get("score", 0))

    verdict = str(review.get("verdict", "reject")).strip().lower()

    threshold = (
        DEFAULT_MIN_SCORE
        if min_score is None
        else _parse_score(min_score) or DEFAULT_MIN_SCORE
    )

    return score >= threshold and verdict == "accept"
