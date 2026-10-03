# agents/orchestrator/step_dispatcher/edit.py

"""Dispatch spécifique pour les steps edit / patch."""

from __future__ import annotations

from typing import Any

from ..handlers.edit import handle_edit
from ..handlers.patch import handle_patch
from .runner import run_controlled, set_last_result


async def dispatch_edit(
    orch: Any,
    ctx: Any,
    step: dict[str, Any],
    meta: dict[str, Any],
    exec_ctx: Any,
) -> Any:
    """
    Exécute un EDIT (et éventuellement un PATCH).

    Le contrôle du parallélisme reste centralisé dans le
    dispatcher. Chaque appel à `run_controlled` correspond à UN
    step, et le sémaphore est relâché entre les deux.

    IMPORTANT
    ---------
    `handle_edit` et `handle_patch` sont eux-mêmes des handlers
    qui ne doivent PAS rappeler `orch.run_controlled()`. Le
    sémaphore est déjà acquis ici (niveau dispatcher).

    Voir la docstring de `StepDispatcher` pour la règle complète.
    """
    # ------------------------------------------------------------------
    # EDIT
    # ------------------------------------------------------------------
    try:
        edit_result = await run_controlled(
            orch,
            handle_edit(orch, step, meta),
        )
    except Exception as exc:
        edit_result = {
            "success": False,
            "error": str(exc),
            "error_type": "edit_handler_exception",
            "exception": type(exc).__name__,
        }

    set_last_result(ctx, edit_result)

    # Pas un patch → on retourne
    if step.get("tool") != "generate_patch_from_instructions":
        return edit_result

    # ------------------------------------------------------------------
    # PATCH
    # ------------------------------------------------------------------
    backup = getattr(exec_ctx, "backup", exec_ctx)

    try:
        patch_result = await run_controlled(
            orch,
            handle_patch(orch, ctx, step, meta, backup),
        )
    except Exception as exc:
        patch_result = {
            "success": False,
            "error": str(exc),
            "error_type": "patch_handler_exception",
            "exception": type(exc).__name__,
        }

    return set_last_result(ctx, patch_result)


__all__ = ["dispatch_edit"]
