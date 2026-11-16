# agents/orchestrator/executor/review/analyzer.py

"""
Analyse du résultat du ReviewerAgent.

Responsabilité unique : interpréter le verdict du reviewer,
décider d'approuver ou de rejeter, déclencher le debugger
si nécessaire.
"""

from __future__ import annotations

import json
from typing import Any

from forgecode.core.logger import LoggerManager

from ..constants import META_REVIEW_RESULT_KEY
from ..debugger.runner import run_debugger
from ..types import RunControlled
from .constants import CTX_REVIEWER_VERDICT_KEY
from .patch_recovery import (
    ensure_patch_from_workspace,
    find_last_write_file,
    find_most_recent_python_file,
    is_no_change_rejection,
    should_auto_approve_write_file,
)
from .plan_analyzer import plan_has_edits


logger = LoggerManager.get_logger(__name__)


# ---------------------------------------------------------------------------
# PUBLIC API
# ---------------------------------------------------------------------------

async def analyze_review_result(
    orch: Any,
    ctx: Any,
    exec_ctx: Any,
    run_controlled: RunControlled,
) -> tuple[Any, dict[str, Any]] | None:
    """Analyse le résultat du ReviewerAgent et décide de la suite."""
    _deserialize_patch(ctx)

    auto_approve = _auto_approve_if_no_edits(ctx, exec_ctx)
    if auto_approve is not None:
        return None

    review_result = _get_review_result(exec_ctx)
    review_result = _try_recover_patch(review_result, ctx)
    _store_review_result(review_result, ctx, exec_ctx)

    if bool(review_result.get("approve", False)):
        logger.info("🔍 [REVIEW] Approved")
        return None

    _record_failure(orch, ctx, review_result)

    logger.info("🔍 [REVIEW] Rejected → running debugger")

    dbg = await run_debugger(
            orch, ctx, exec_ctx,
            run_controlled=run_controlled,
    )
    return dbg


# ---------------------------------------------------------------------------
# HELPERS
# ---------------------------------------------------------------------------

def _deserialize_patch(ctx: Any) -> None:
    """Normalize ctx.metadata['patch'].

    - None / "" → None (no patch: normal)
    - dict      → kept as-is (pre_generation already produced a dict)
    - unified diff → kept as-is (legitimate format from
      generate_patch_from_instructions)
    - JSON string → parsed via json.loads
    - other     → warning (unexpected)
    """
    if not hasattr(ctx, "metadata"):
        return
    if not isinstance(ctx.metadata, dict):
        return

    patch = ctx.metadata.get("patch")

    if patch is None or patch == "":
        ctx.metadata["patch"] = None
        return

    if isinstance(patch, dict):
        return

    if isinstance(patch, str):
        # Unified diff is a legitimate format (not JSON)
        if _looks_like_unified_diff(patch):
            logger.debug("🔍 [REVIEW] Patch is a unified diff")
            return

        # Otherwise, try to parse as JSON
        try:
            ctx.metadata["patch"] = json.loads(patch)
            logger.debug("🔍 [REVIEW] Deserialized patch from JSON string")
        except (json.JSONDecodeError, TypeError) as e:
            logger.warning(
                "⚠️ [REVIEW] Could not deserialize patch string: %s", e
            )
            ctx.metadata["patch"] = None
        return

    logger.warning(
        "⚠️ [REVIEW] Invalid patch type: %s", type(patch).__name__
    )
    ctx.metadata["patch"] = None


def _looks_like_unified_diff(text: str) -> bool:
    """Return True if `text` starts like a unified diff."""
    if not isinstance(text, str):
        return False
    stripped = text.lstrip()
    return (
        stripped.startswith("---")
        or stripped.startswith("+++")
        or stripped.startswith("@@")
        or stripped.startswith("diff --git")
    )


def _auto_approve_if_no_edits(ctx: Any, exec_ctx: Any) -> Any | None:
    plan = getattr(exec_ctx, "plan", None)

    if plan_has_edits(plan):
        return None

    logger.info("🔍 [REVIEW] No edits in plan, auto-approving")

    review_result = {"approve": True, "issues": []}
    _store_review_result(review_result, ctx, exec_ctx)

    return review_result


def _get_review_result(exec_ctx: Any) -> dict[str, Any]:
    meta = getattr(exec_ctx, "meta", None)
    if meta is None:
        return _invalid_result()

    result = meta.get(META_REVIEW_RESULT_KEY)
    if result is None:
        return _invalid_result()

    return _parse_result(result)


def _parse_result(result: Any) -> dict[str, Any]:
    if isinstance(result, str):
        try:
            parsed = json.loads(result)
            if isinstance(parsed, dict):
                return parsed
        except (json.JSONDecodeError, TypeError):
            pass

    if isinstance(result, dict):
        return result

    logger.warning("⚠️ [REVIEW] Invalid result: %r", result)
    return _invalid_result()


def _invalid_result() -> dict[str, Any]:
    return {
        "approve": False,
        "valid": False,
        "issues": ["Reviewer returned an invalid result"],
    }


def _try_recover_patch(
    review_result: dict[str, Any],
    ctx: Any,
) -> dict[str, Any]:
    issues = review_result.get("issues", [])
    if not isinstance(issues, list):
        issues = [str(issues)] if issues else []

    if not is_no_change_rejection(issues):
        return review_result

    logger.debug("🔧 [REVIEW] Attempting patch recovery")

    file_path = find_last_write_file(ctx)
    if not file_path:
        file_path = find_most_recent_python_file(ctx)
    if not file_path:
        return review_result

    if not ensure_patch_from_workspace(ctx, file_path):
        return review_result

    logger.info("🔍 [REVIEW] Patch recovered for: %s", file_path)

    if should_auto_approve_write_file(ctx):
        review_result["approve"] = True
        review_result["issues"] = []
        review_result["auto_approved"] = True
        review_result["reason"] = "File was written to workspace"

    return review_result


def _store_review_result(
    review_result: dict[str, Any],
    ctx: Any,
    exec_ctx: Any,
) -> None:
    if exec_ctx is not None:
        meta = getattr(exec_ctx, "meta", None)
        if meta is not None:
            meta[META_REVIEW_RESULT_KEY] = review_result

    if ctx is not None and hasattr(ctx, "metadata"):
        ctx.metadata[CTX_REVIEWER_VERDICT_KEY] = review_result

    logger.debug("🔧 [REVIEW] Result stored: %s", review_result)


def _record_failure(
    orch: Any,
    ctx: Any,
    review_result: dict[str, Any],
) -> None:
    if orch is None:
        return

    issues = review_result.get("issues", [])
    if not isinstance(issues, list):
        issues = [str(issues)] if issues else []

    try:
        record_failure = getattr(orch, "record_failure", None)
        if record_failure is not None:
            record_failure(
                plan="Review rejected",
                error="Review rejected",
                issues=issues or ["Review rejected"],
            )
            logger.debug("🔧 [REVIEW] Failure recorded")

        inject_state = getattr(orch, "inject_autonomous_state", None)
        if inject_state is not None and ctx is not None:
            inject_state(ctx)

    except Exception as e:  # noqa: BLE001
        logger.warning("⚠️ [REVIEW] Failed to record failure: %s", e)


__all__ = ["analyze_review_result"]
