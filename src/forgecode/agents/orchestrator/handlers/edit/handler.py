# agents/orchestrator/handlers/edit/handler.py

"""
Handler EDIT - Point d'entrée principal.

Ce module est maintenant ultra-simplifié : il délègue
toute la logique au dispatcher.
"""

from __future__ import annotations

from typing import Any

from .dispatcher import dispatch_edit


async def handle_edit(
    orch: Any,
    step: dict[str, Any],
    meta: dict[str, Any],
) -> str:
    """
    Handler EDIT.

    Délègue au dispatcher qui route vers le bon handler.
    """
    return await dispatch_edit(orch, step, meta)
