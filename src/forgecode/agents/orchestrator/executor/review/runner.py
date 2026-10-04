# agents/orchestrator/executor/review/runner.py

"""
Exécution du ReviewerAgent.

Responsabilité unique : invoquer le reviewer, normaliser
son résultat, et écrire dans meta["review_result"].
"""

from __future__ import annotations

import json
from typing import Any

from forgecode.core.logger import LoggerManager

from ..types import RunControlled
from .agent_provider import get_reviewer_agent
from .constants import (
    META_REVIEW_RESULT_KEY,
    META_TIMELINE_KEY,
    TIMELINE_REVIEWER_EXECUTED,
)
from .context_preparer import prepare_review_context

logger = LoggerManager.get_logger(__name__)


# ---------------------------------------------------------------------------
# PUBLIC API
# ---------------------------------------------------------------------------

async def run_reviewer(
    orch: Any,
    ctx: Any,
    exec_ctx: Any,
    run_controlled: RunControlled,
) -> Any:
    """
    Lance le ReviewerAgent et stocke le résultat.

    Écrit dans :
        - exec_ctx.meta[META_REVIEW_RESULT_KEY]  (résultat parsé)
        - exec_ctx.meta[META_TIMELINE_KEY]       (timeline)
        - ctx.metadata[CTX_REVIEWER_VERDICT_KEY] (verdict)

    Args:
        orch: Orchestrateur
        ctx: Contexte de l'agent
        exec_ctx: ExecutionContext
        run_controlled: Contrôle du parallélisme (None si le
            sémaphore est déjà tenu par le dispatcher).

    Returns:
        Le résultat brut du reviewer (str ou dict)
    """
    logger.info("🔍 [REVIEW] Running ReviewerAgent")

    reviewer = get_reviewer_agent(orch)
    prepare_review_context(ctx)

    result = await _execute_reviewer(reviewer, ctx, run_controlled)

    _update_meta(exec_ctx, result)
    _update_context(ctx, result)

    return result


# ---------------------------------------------------------------------------
# HELPERS
# ---------------------------------------------------------------------------

async def _execute_reviewer(
    reviewer: Any,
    ctx: Any,
    run_controlled: RunControlled,
) -> Any:
    """
    Exécute le reviewer et capture les exceptions.

    Si `run_controlled` est None, le sémaphore est déjà tenu
    par l'appelant (dispatcher) → exécution directe.
    """
    try:
        if run_controlled is None:
            result = await reviewer.run(ctx)
        else:
            result = await run_controlled(None, reviewer.run(ctx))

        logger.debug("🔧 [REVIEW] Raw result: %r", result)
        return result

    except Exception as exc:  # noqa: BLE001
        logger.exception("💥 [REVIEW] ReviewerAgent failed")
        return json.dumps({
            "approve": False,
            "valid": False,
            "issues": [f"ReviewerAgent failed: {exc}"],
            "error": str(exc),
            "exception": type(exc).__name__,
        })


def _update_meta(exec_ctx: Any, result: Any) -> None:
    """Met à jour exec_ctx.meta avec le résultat."""
    if exec_ctx is None:
        return

    meta = getattr(exec_ctx, "meta", None)
    if meta is None:
        return

    meta.setdefault(META_TIMELINE_KEY, []).append(
        TIMELINE_REVIEWER_EXECUTED
    )

    parsed = _parse_result(result)
    meta[META_REVIEW_RESULT_KEY] = parsed


def _update_context(ctx: Any, result: Any) -> None:
    """Expose le verdict dans ctx.metadata pour le debugger."""
    if ctx is None:
        return
    if not hasattr(ctx, "metadata"):
        return

    from .constants import CTX_REVIEWER_VERDICT_KEY
    ctx.metadata[CTX_REVIEWER_VERDICT_KEY] = _parse_result(result)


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

    return {
        "approve": False,
        "valid": False,
        "issues": ["Reviewer returned an invalid result"],
    }


__all__ = ["run_reviewer"]
