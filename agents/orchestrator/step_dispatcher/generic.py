# agents/orchestrator/step_dispatcher/generic.py

"""Dispatch générique pour les handlers standard."""

from __future__ import annotations

from typing import Any

from .constants import Handler
from .runner import run_controlled, set_last_result


def _normalize_execute_step(step: dict[str, Any]) -> None:
    """Normalise un step 'execute' en garantissant la présence de 'args'."""
    if step.get("type") != "execute":
        return

    if "args" in step:
        return

    step["args"] = {
        k: v for k, v in step.items() if k not in ("type", "tool")
    }


async def dispatch_handler(
    orch: Any,
    ctx: Any,
    step: dict[str, Any],
    meta: dict[str, Any],
    handler: Handler,
) -> Any:
    """
    Exécute un handler sous le contrôle du dispatcher.

    Le handler reçoit directement le step original.
    Le contrôle du parallélisme est centralisé ici.
    """
    _normalize_execute_step(step)

    try:
        result = await run_controlled(
            orch,
            handler(orch, ctx, step, meta),
        )
    except Exception as exc:
        result = {
            "success": False,
            "error": str(exc),
            "error_type": "handler_exception",
            "exception": type(exc).__name__,
        }

    return set_last_result(ctx, result)


__all__ = ["dispatch_handler"]
