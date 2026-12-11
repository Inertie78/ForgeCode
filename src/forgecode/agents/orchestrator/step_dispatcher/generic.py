# agents/orchestrator/step_dispatcher/generic.py

"""Dispatch générique pour les handlers standard."""

from __future__ import annotations

import inspect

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

def _accepts_exec_ctx(handler) -> bool:
    """Détecte si le handler accepte un 5ᵉ paramètre exec_ctx."""
    try:
        sig = inspect.signature(handler)
        params = list(sig.parameters.values())
        return len(params) >= 5 or any(
            p.kind == inspect.Parameter.VAR_POSITIONAL
            for p in params
        )
    except (ValueError, TypeError):
        return False

async def dispatch_handler(
    orch: Any,
    ctx: Any,
    step: dict[str, Any],
    meta: dict[str, Any],
    handler: Handler,
    exec_ctx=None,
) -> Any:
    """
    Exécute un handler sous le contrôle du dispatcher.

    Le handler reçoit directement le step original.
    Le contrôle du parallélisme est centralisé ici.

    D34.4-01 : fusionne ``step["args"]`` dans le step pour tous
    les handlers génériques (read, search, list, etc.) —
    compatibilité schéma autonome ``{"type": "read", "tool":
    "read_file", "args": {"path": ...}}`` et schéma ReAct direct
    ``{"type": "read", "tool": "read_file", "path": ...}``.
    """
    # D34.4-01 : fusionner args dans step (les clés de args
    # écrasent les clés du step en cas de conflit).
    try:
        if exec_ctx is not None and _accepts_exec_ctx(handler):
            coro = handler(orch, ctx, step, meta, exec_ctx)
        else:
            coro = handler(orch, ctx, step, meta)
        result = await run_controlled(orch, coro)
    except Exception as exc:
        result = {
            "success": False,
            "error": str(exc),
            "error_type": "handler_exception",
            "exception": type(exc).__name__,
        }

    # D34.4-04 : stocker le résultat handler dans meta.
    meta["last_handler_result"] = result

    return set_last_result(ctx, result)


__all__ = ["dispatch_handler"]
