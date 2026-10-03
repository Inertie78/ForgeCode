# agents/orchestrator/step_dispatcher/runner.py

"""Helpers transverses : exécution contrôlée et synchronisation ctx."""

from __future__ import annotations

from typing import Any, Awaitable


async def run_controlled(
    orch: Any,
    coro: Awaitable[Any],
) -> Any:
    """
    Exécute une coroutine sous le contrôle du parallélisme.

    Le dispatcher est le propriétaire du contrôle de concurrence.
    Les handlers ne doivent pas appeler eux-mêmes run_controlled().
    """
    if coro is None:
        return None

    if orch is None:
        return await coro

    run_controlled_fn = getattr(orch, "run_controlled", None)

    if run_controlled_fn is None:
        return await coro

    return await run_controlled_fn(coro)


def set_last_result(ctx: Any, result: Any) -> Any:
    """Synchronise le résultat courant avec AgentContext."""
    if ctx is not None:
        ctx.last_result = result

    return result


__all__ = ["run_controlled", "set_last_result"]
