# agents/orchestrator/executor/review/handler.py

"""
Points d'entrée du module review.

Deux APIs distinctes :
    - handle_review_step   : appelé par le StepDispatcher
                             (exécute le reviewer puis analyse)
    - handle_review_result : appelé par le post_handler
                             (analyse un résultat déjà obtenu)
"""

from __future__ import annotations

from typing import Any, Awaitable, Callable, cast

from forgecode.core.logger import LoggerManager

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
    logger.info("🔍 [REVIEW] handle_review_step (dispatcher)")

    # Créer un exec_ctx local pour l'analyse
    exec_ctx = _make_exec_ctx(meta)
    run_controlled = _default_run_controlled(orch)

    # Étape 1 : exécuter le reviewer
    await run_reviewer(
        orch=orch,
        ctx=ctx,
        exec_ctx=exec_ctx,
        run_controlled=run_controlled,
    )

    # Étape 2 : analyser le résultat
    return await analyze_review_result(
        orch=orch,
        ctx=ctx,
        exec_ctx=exec_ctx,
        run_controlled=run_controlled,
    )


# ---------------------------------------------------------------------------
# API 2 — POST_HANDLER (analyse seule)
# ---------------------------------------------------------------------------

async def handle_review_result(
    result: Any,
    orch: Any,
    ctx: Any,
    exec_ctx: Any,
    run_controlled: Callable[[Any, Awaitable[Any]], Awaitable[Any]],
) -> tuple[Any, dict[str, Any]] | None:
    """
    Point d'entrée pour le post_handler.

    Analyse un résultat de reviewer déjà obtenu.
    Écrit le résultat dans exec_ctx.meta["review_result"] avant analyse.
    """
    logger.info("🔍 [REVIEW] handle_review_result (post_handler)")

    # Écrire le résultat brut dans exec_ctx.meta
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


def _default_run_controlled(
    orch: Any,
) -> Callable[[Any, Awaitable[Any]], Awaitable[Any]]:
    """Retourne une fonction run_controlled par défaut."""
    async def _run_controlled(_orch: Any, coro: Awaitable[Any]) -> Any:
        if orch is None:
            return await coro

        run = getattr(orch, "run_controlled", None)

        if callable(run):
            return await cast(Awaitable[Any], run(coro))

        return await coro

    return _run_controlled


__all__ = ["handle_review_step", "handle_review_result"]
