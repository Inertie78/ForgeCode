# agents/orchestrator/executor/review/handler.py

"""
Points d'entrée du module review.

Deux APIs distinctes :
    - handle_review_step   : appelé par le StepDispatcher
                             (exécute le reviewer puis analyse)
    - handle_review_result : appelé par le post_handler
                             (analyse un résultat déjà obtenu)

⚠️ RÈGLE ARCHITECTURALE (voir base.AgentOrchestrator.run_controlled) :
    Le dispatcher acquiert `parallel_semaphore` AVANT d'appeler
    ce handler. Le sémaphore n'étant PAS réentrant, ce module
    NE DOIT JAMAIS rappeler `run_controlled` — il doit passer
    `run_controlled=None` aux sous-appels.
"""

from __future__ import annotations

from typing import Any

from forgecode.core.logger import LoggerManager

from ..types import RunControlled
from .analyzer import analyze_review_result
from .runner import run_reviewer

logger = LoggerManager.get_logger(__name__)


# ---------------------------------------------------------------------------
# API 1 — DISPATCHER (exécuter + analyser)
# ---------------------------------------------------------------------------

async def handle_review_step(
    orch: Any,
    ctx: Any,
    step: Any,
    meta: Any,
    exec_ctx=None,
) -> Any:
    """
    Point d'entrée pour le StepDispatcher.

    Exécute le reviewer puis analyse le résultat.

    Args:
        orch: Orchestrateur
        ctx: AgentContext
        step: Step à exécuter
        meta: Métadonnées du dispatcher

    Returns:
        None si approuvé
        (result, meta) si rejeté (déclenche le debugger)
    """

    if exec_ctx is None:
        exec_ctx = _make_exec_ctx(meta)   # fallback compat
    logger.info("🔍 [REVIEW] handle_review_step (dispatcher)")

    # Le dispatcher a déjà acquis le sémaphore. On passe None pour
    # éviter la réentrance (deadlock, cf. base.run_controlled).
    await run_reviewer(
        orch=orch,
        ctx=ctx,
        exec_ctx=exec_ctx,
        run_controlled=None,
    )

    return await analyze_review_result(
        orch=orch,
        ctx=ctx,
        exec_ctx=exec_ctx,
        run_controlled=None,
    )


# ---------------------------------------------------------------------------
# API 2 — POST_HANDLER (analyse seule)
# ---------------------------------------------------------------------------

async def handle_review_result(
    result: Any,
    orch: Any,
    ctx: Any,
    exec_ctx: Any,
    run_controlled: RunControlled,
) -> tuple[Any, dict[str, Any]] | None:
    """
    Point d'entrée pour le post_handler.

    Analyse un résultat de reviewer déjà obtenu.
    Écrit le résultat dans exec_ctx.meta["review_result"] avant analyse.

    Note : `run_controlled` reste un paramètre (contrairement à
    `handle_review_step`) car le post_handler peut être appelé
    dans un contexte où le sémaphore n'est PAS tenu.
    """
    logger.info("🔍 [REVIEW] handle_review_result (post_handler)")

    if exec_ctx is not None:
        meta = getattr(exec_ctx, "meta", None)
        if isinstance(meta, dict):
            meta["review_result"] = result

    return await analyze_review_result(
        orch=orch,
        ctx=ctx,
        exec_ctx=exec_ctx,
        run_controlled=run_controlled,
    )


# ---------------------------------------------------------------------------
# HELPERS
# ---------------------------------------------------------------------------

def _make_exec_ctx(meta: Any) -> Any:
    """Crée un exec_ctx minimal pour le mode dispatcher."""

    class _LocalExecCtx:
        def __init__(self, meta_dict: dict) -> None:
            self.meta = meta_dict if isinstance(meta_dict, dict) else {}
            self.plan = None

    return _LocalExecCtx(meta)


__all__ = ["handle_review_step", "handle_review_result"]
