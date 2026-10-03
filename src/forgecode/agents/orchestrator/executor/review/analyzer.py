# agents/orchestrator/executor/review/analyzer.py

"""
Analyse du résultat du ReviewerAgent.

Responsabilité unique : interpréter le verdict du reviewer,
décider d'approuver ou de rejeter, déclencher le debugger
si nécessaire.
"""

from __future__ import annotations

import json
from typing import Any, Awaitable, Callable, TypeVar

from forgecode.core.logger import LoggerManager

from ..constants import META_REVIEW_RESULT_KEY
from ..debugger.runner import run_debugger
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

T = TypeVar("T")


# ---------------------------------------------------------------------------
# PUBLIC API
# ---------------------------------------------------------------------------

async def analyze_review_result(
    orch: Any,
    ctx: Any,
    exec_ctx: Any,
    run_controlled: Callable[[Any, Awaitable[T]], Awaitable[T]],
) -> tuple[Any, dict[str, Any]] | None:
    """
    Analyse le résultat du ReviewerAgent et décide de la suite.

    Args:
        orch: Orchestrateur
        ctx: Contexte de l'agent
        exec_ctx: ExecutionContext
        run_controlled: Fonction de contrôle du parallélisme

    Returns:
        None si approuvé (continuer le plan)
        (result, meta) si rejeté (déclenche le debugger)
    """
    # 1. Désérialiser le patch si nécessaire
    _deserialize_patch(ctx)

    # 2. Auto-approuver si pas d'edits dans le plan
    auto_approve = _auto_approve_if_no_edits(ctx, exec_ctx)
    if auto_approve is not None:
        return None

    # 3. Récupérer le résultat du reviewer
    review_result = _get_review_result(exec_ctx)

    # 4. Récupération de patch si rejet pour "no changes"
    review_result = _try_recover_patch(review_result, ctx)

    # 5. Stocker le verdict
    _store_review_result(review_result, ctx, exec_ctx)

    # 6. Approuvé ?
    if bool(review_result.get("approve", False)):
        logger.info("🔍 [REVIEW] Approved")
        return None

    # 7. Rejeté → enregistrer l'échec
    _record_failure(orch, ctx, review_result)

    # 8. Lancer le debugger
    logger.info("🔍 [REVIEW] Rejected → running debugger")
    return await run_debugger(orch, ctx, exec_ctx, run_controlled)


# ---------------------------------------------------------------------------
# HELPERS
# ---------------------------------------------------------------------------

def _deserialize_patch(ctx: Any) -> None:
    """Désérialise le patch s'il est stocké en string JSON."""
    if not hasattr(ctx, "metadata"):
        return
    if not isinstance(ctx.metadata, dict):
        return

    patch = ctx.metadata.get("patch")
    if not isinstance(patch, str):
        return

    try:
        ctx.metadata["patch"] = json.loads(patch)
        logger.info("🔍 [REVIEW] Deserialized patch")
    except (json.JSONDecodeError, TypeError) as e:
        logger.warning("⚠️ [REVIEW] Could not deserialize patch: %s", e)


def _auto_approve_if_no_edits(
    ctx: Any,
    exec_ctx: Any,
) -> Any | None:
    """Auto-approuve si le plan ne contient pas d'edits."""
    plan = getattr(exec_ctx, "plan", None)

    if plan_has_edits(plan):
        return None

    logger.info("🔍 [REVIEW] No edits in plan, auto-approving")

    review_result = {"approve": True, "issues": []}
    _store_review_result(review_result, ctx, exec_ctx)

    return review_result


def _get_review_result(exec_ctx: Any) -> dict[str, Any]:
    """Récupère le résultat du reviewer depuis meta."""
    meta = getattr(exec_ctx, "meta", None)
    if meta is None:
        return _invalid_result()

    result = meta.get(META_REVIEW_RESULT_KEY)
    if result is None:
        return _invalid_result()

    return _parse_result(result)


def _parse_result(result: Any) -> dict[str, Any]:
    """Parse le résultat en dict."""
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
    """Tente de récupérer un patch si rejet 'no changes'."""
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
    """Stocke le verdict dans meta et ctx."""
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
    """Enregistre l'échec dans l'orchestrateur."""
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

    except Exception as e:
        logger.warning("⚠️ [REVIEW] Failed to record failure: %s", e)


__all__ = ["analyze_review_result"]
