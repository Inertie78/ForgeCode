# agents/orchestrator/executor/review/handler.py

"""
Handler du ReviewerAgent.

Responsabilité unique : traiter le retour du reviewer
déjà exécuté par le dispatcher.
"""

from __future__ import annotations

import json
from typing import Any, Awaitable, Callable, TypeVar

from forgecode.core.logger import LoggerManager

from ..constants import (
    META_REVIEW_RESULT_KEY,
)
from ..debugger.runner import run_debugger
from .patch_recovery import (
    ensure_patch_from_workspace,
    find_last_write_file,
    find_most_recent_python_file,
    is_no_change_rejection,
    should_auto_approve_write_file,
)
from .plan_analyzer import plan_has_edits


# ---------------------------------------------------------------------------
# LOGGER
# ---------------------------------------------------------------------------

logger = LoggerManager.get_logger(__name__)

T = TypeVar("T")


# ---------------------------------------------------------------------------
# PUBLIC API
# ---------------------------------------------------------------------------

async def handle_review_step(
    result: Any,
    orch: Any,
    ctx: Any,
    exec_ctx: Any,
    run_controlled: Callable[[Any, Awaitable[T]], Awaitable[T]],
) -> tuple[Any, dict[str, Any]] | None:
    """
    Analyse le résultat du ReviewerAgent déjà exécuté
    par le dispatcher.

    Le ReviewerAgent n'est jamais relancé ici.

    Args:
        result: Résultat du reviewer
        orch: Orchestrateur
        ctx: Contexte de l'agent
        exec_ctx: ExecutionContext
        run_controlled: Fonction de contrôle du parallélisme

    Returns:
        None si approuvé (continuer)
        (result, meta) si rejeté (avec debugger)
    """
    # 1. Désérialiser le patch si nécessaire
    _deserialize_patch(ctx)

    # 2. Auto-approuver si pas d'edits dans le plan
    auto_approve_result = _auto_approve_if_no_edits(
        result,
        ctx,
        exec_ctx,
    )

    if auto_approve_result is not None:
        return None

    # 3. Parser le résultat
    review_result = _parse_review_result(result)

    # 4. Récupération de patch si rejet pour "no changes"
    review_result = _try_recover_patch(
        review_result,
        ctx,
    )

    # 5. Stocker le verdict
    _store_review_result(review_result, ctx, exec_ctx)

    # 6. Approuvé ?
    if bool(review_result.get("approve", False)):
        return None

    # 7. Rejeté → enregistrer l'échec
    _record_failure(orch, ctx, result, review_result)

    # 8. Lancer le debugger
    from ..logger import log_review_rejected
    log_review_rejected()

    return await run_debugger(
        orch,
        ctx,
        exec_ctx,
        run_controlled,
    )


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
        logger.info("🔍 [EXECUTOR] Deserialized patch in review handler")
    except (json.JSONDecodeError, TypeError) as e:
        logger.warning(
            "⚠️ [EXECUTOR] Could not deserialize patch: %s",
            e,
        )


def _auto_approve_if_no_edits(
    result: Any,
    ctx: Any,
    exec_ctx: Any,
) -> Any | None:
    """
    Auto-approuve si le plan ne contient pas d'edits.

    Returns:
        None si pas d'auto-approve
        result si auto-approuvé
    """
    plan = getattr(exec_ctx, "plan", None)

    if plan_has_edits(plan):
        return None

    logger.info(
        "🔍 [EXECUTOR] No edits in plan, auto-approving review"
    )

    review_result = {"approve": True, "issues": []}

    exec_ctx.meta[META_REVIEW_RESULT_KEY] = review_result

    if hasattr(ctx, "metadata"):
        ctx.metadata["reviewer_verdict"] = review_result

    return review_result


def _parse_review_result(result: Any) -> dict[str, Any]:
    """Parse le résultat du reviewer en dict."""
    review_result = result

    # Parser si c'est une string JSON
    if isinstance(review_result, str):
        try:
            parsed = json.loads(review_result)
            if isinstance(parsed, dict):
                review_result = parsed
        except (json.JSONDecodeError, TypeError):
            pass

    # Vérifier que c'est un dict
    if isinstance(review_result, dict):
        return review_result

    logger.warning(
        "⚠️ [EXECUTOR] Reviewer returned invalid result: %r",
        review_result,
    )

    return {
        "approve": False,
        "valid": False,
        "issues": ["Reviewer returned an invalid result"],
    }


def _try_recover_patch(
    review_result: dict[str, Any],
    ctx: Any,
) -> dict[str, Any]:
    """
    Tente de récupérer un patch si le reviewer a rejeté
    pour cause d'absence de modifications.
    """
    issues = review_result.get("issues", [])

    if not isinstance(issues, list):
        issues = [str(issues)] if issues else []

    if not is_no_change_rejection(issues):
        return review_result

    logger.debug(
        "🔧 [EXECUTOR] Reviewer rejected due to 'no changes', "
        "🔧 attempting to generate patch from workspace"
    )

    # Chercher le fichier à patcher
    file_path = find_last_write_file(ctx)

    if not file_path:
        file_path = find_most_recent_python_file(ctx)

    if not file_path:
        return review_result

    # Générer le patch
    patch_generated = ensure_patch_from_workspace(ctx, file_path)

    if not patch_generated:
        return review_result

    logger.info(
        "🔍 [EXECUTOR] Patch generated for reviewer: %s",
        file_path,
    )

    # Auto-approuver write_file
    if should_auto_approve_write_file(ctx):
        review_result["approve"] = True
        review_result["issues"] = []
        review_result["auto_approved"] = True
        review_result["reason"] = "File was written to workspace"

        logger.info(
            "🔍 [EXECUTOR] Auto-approved write_file "
            "based on workspace content"
        )

    return review_result


def _store_review_result(
    review_result: dict[str, Any],
    ctx: Any,
    exec_ctx: Any,
) -> None:
    """Stocke le verdict du reviewer."""
    exec_ctx.meta[META_REVIEW_RESULT_KEY] = review_result

    if hasattr(ctx, "metadata"):
        ctx.metadata["reviewer_verdict"] = review_result

    logger.debug(
        "🔧 [EXECUTOR] Review result: %s",
        review_result,
    )


def _record_failure(
    orch: Any,
    ctx: Any,
    result: Any,
    review_result: dict[str, Any],
) -> None:
    """
    Enregistre l'échec dans l'orchestrateur.

    CRITICAL :
        Le planner est ré-invoqué après le debugger.
        L'historique des échecs doit être mis à jour MAINTENANT.
    """
    if orch is None:
        return

    issues = review_result.get("issues", [])

    if not isinstance(issues, list):
        issues = [str(issues)] if issues else []

    try:
        record_failure = getattr(orch, "record_failure", None)

        if record_failure is not None:
            record_failure(
                plan=str(result)[:200] if result else "Unknown plan",
                error="Review rejected",
                issues=issues if issues else ["Review rejected"],
            )

            logger.debug(
                "🔧 [EXECUTOR] Recorded failure in orchestrator"
            )

        inject_state = getattr(orch, "inject_autonomous_state", None)

        if inject_state is not None and ctx is not None:
            inject_state(ctx)

            logger.debug(
                "🔧 [EXECUTOR] Injected updated state into context"
            )

    except Exception as e:
        logger.warning(
            "⚠️ [EXECUTOR] Failed to record failure: %s",
            e,
        )
