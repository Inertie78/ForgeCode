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

    D34.4-01 : les arguments du tool (``path``, ``content``, etc.)
    sont attendus **au niveau du step** par ``write_file``,
    ``edit_file``, etc. Si le LLM a produit un sous-dict ``args``
    (schéma autonome), on le fusionne au niveau racine pour
    compatibilité. Les clés de ``args`` écrasent les clés du step
    en cas de conflit.

    Voir la docstring de `StepDispatcher` pour la règle complète.
    """
    # D34.4-01 : fusionner args dans step (compatibilité schéma
    # autonome ``{"type": "edit", "tool": "write_file",
    # "args": {"path": ...}}`` et schéma ReAct direct
    # ``{"type": "edit", "tool": "write_file", "path": ...}``).
    if isinstance(step.get("args"), dict):
        merged = {**step, **step["args"]}
        merged.pop("args", None)
        step = merged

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

    # D34.4-04 : stocker le résultat EDIT dans meta (pas ctx, qui
    # est écrasé par les steps suivants). _semantic_gate lit
    # meta["last_edit_result"] pour détecter write_file réussi.
    meta["last_edit_result"] = edit_result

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
