# agents/orchestrator/executor/retry/helpers.py

"""Helpers transverses de la boucle de retry."""

from __future__ import annotations

from typing import Any

from forgecode.core.logger import LoggerManager

from ..constants import (
    META_DEBUG_RESULT_KEY,
    META_MAX_RETRIES_KEY,
    META_TIMELINE_KEY,
)
from ..logger import log_complete
from .constants import DEFAULT_MAX_RETRIES

logger = LoggerManager.get_logger(__name__)


# ---------------------------------------------------------------------------
# MAX RETRIES
# ---------------------------------------------------------------------------

def resolve_max_retries(exec_ctx: Any) -> int:
    """Résout max_retries de manière sécurisée."""
    try:
        return max(
            0,
            int(
                exec_ctx.meta.get(
                    META_MAX_RETRIES_KEY,
                    DEFAULT_MAX_RETRIES,
                )
            ),
        )
    except (TypeError, ValueError):
        logger.warning(
            "⚠️ [EXECUTOR] Invalid max_retries value; "
            "⚠️ using default=%d",
            DEFAULT_MAX_RETRIES,
        )
        exec_ctx.meta[META_MAX_RETRIES_KEY] = DEFAULT_MAX_RETRIES
        return DEFAULT_MAX_RETRIES


def handle_max_retries(
    result: Any,
    exec_ctx: Any,
) -> tuple[Any, dict[str, Any]]:
    """Gère le dépassement du nombre max de retries."""
    logger.error(
        "🚨 [EXECUTOR] Maximum retry count reached: %d",
        exec_ctx.meta.get(META_MAX_RETRIES_KEY, DEFAULT_MAX_RETRIES),
    )

    final_result = {
        "success": False,
        "error": "Maximum retry count reached",
        "last_result": result,
        "debugger": exec_ctx.meta.get(META_DEBUG_RESULT_KEY),
        "execution_stopped": True,
    }

    log_complete(final_result, exec_ctx.meta)

    return final_result, exec_ctx.meta


def prepare_next_attempt(
    retry_number: int,
    max_retries: int,
    exec_ctx: Any,
) -> None:
    """Prépare la tentative suivante."""
    logger.warning(
        "⚠️ [EXECUTOR] Retrying plan (attempt %d/%d)",
        retry_number + 1,
        max_retries + 1,
    )

    exec_ctx.meta.setdefault(
        META_TIMELINE_KEY,
        [],
    ).append(
        "[Retry] "
        f"Restarting plan after debugger "
        f"(attempt {retry_number + 1})"
    )

    # IMPORTANT :
    # Pas de nouveau snapshot.
    # Le snapshot initial reste la référence propre.


# ---------------------------------------------------------------------------
# RUN CONTROLLED
# ---------------------------------------------------------------------------

def make_run_controlled(orch: Any):
    """
    Crée une fonction run_controlled compatible avec les
    handlers (review, test, debugger).
    """
    async def _run_controlled(orch_arg: Any, coro: Any) -> Any:
        if coro is None:
            return None

        target_orch = orch_arg or orch

        if target_orch is None:
            return await coro

        return await target_orch.run_controlled(coro)

    return _run_controlled


__all__ = [
    "resolve_max_retries",
    "handle_max_retries",
    "prepare_next_attempt",
    "make_run_controlled",
]
