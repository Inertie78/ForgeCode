# agents/orchestrator/executor/step/dispatch.py

"""Appel du dispatcher de steps.

Responsabilité :
    - _dispatch_step : délègue l'exécution effective au dispatcher,
      après avoir loggé le type de step.
"""

from __future__ import annotations

from typing import Any

from forgecode.core.logger import LoggerManager

from .step_type import _normalize_step_type

logger = LoggerManager.get_logger(__name__)


async def _dispatch_step(
    orch: Any,
    dispatcher: Any,
    ctx: Any,
    step: dict[str, Any],
    exec_ctx: Any,
) -> Any:
    """Appelle le dispatcher."""
    step_type = _normalize_step_type(step)

    logger.info(
        "🔍 [EXECUTOR] DISPATCHING step: %s",
        step_type,
    )

    return await dispatcher.dispatch(
        orch,
        ctx,
        step,
        exec_ctx.meta,
        exec_ctx,
    )


__all__ = [
    "_dispatch_step",
]
