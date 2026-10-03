# agents/orchestrator/step_dispatcher/ast_edit.py

"""Dispatch spécifique pour les steps ast_edit."""

from __future__ import annotations

from typing import Any

from .preconditions import prepare_ast_params, resolve_ast_edit_tool
from .runner import run_controlled, set_last_result


def _extract_error_message(result: Any) -> str:
    """Extrait le message d'erreur d'un résultat de tool."""
    if isinstance(result, dict):
        return result.get("error", "Unknown error")
    return str(result)


def _consume_force_ast_error(
    ctx: Any,
    result: Any,
) -> dict[str, Any]:
    """
    Si ctx.force_ast_error est actif, le désactive et retourne
    un résultat d'erreur forcée encapsulant le résultat original.
    """
    try:
        ctx.force_ast_error = False
    except Exception:
        pass

    return {
        "success": False,
        "error": "Forced AST error",
        "error_type": "invalid_ast",
        "forced": True,
        "original_result": result,
    }


async def _execute_ast_tool(
    orch: Any,
    tool: Any,
    params: dict[str, Any],
) -> Any:
    """
    Exécute le tool ast_edit et retourne son résultat brut.

    IMPORTANT — PARALLÉLISME
    ------------------------
    `run_controlled` est appelé ICI, au niveau dispatcher.
    C'est le SEUL niveau autorisé à acquérir le sémaphore.

    Le tool `ast_edit` (dans tools/ast/) ne doit PAS rappeler
    `orch.run_controlled()`.

    En cas d'exception, retourne un dict d'erreur structuré.
    """
    try:
        result = await run_controlled(
            orch,
            tool.run(
                path=params["path"],
                language=params["language"],
                operation=params["operation"],
                target=params["target"],
            ),
        )

        # Si le résultat est un _AsyncResult, l'attendre
        if hasattr(result, "__await__"):
            result = await result

        return result

    except Exception as exc:
        return {
            "success": False,
            "error": str(exc),
            "error_type": "ast_tool_exception",
            "exception": type(exc).__name__,
        }


async def dispatch_ast_edit(
    orch: Any,
    ctx: Any,
    step: dict[str, Any],
    logger: Any,
) -> Any:
    """
    Exécute ast_edit sous contrôle du dispatcher.

    Orchestration :
        1. Résolution du tool (pré-conditions)
        2. Préparation des paramètres
        3. Exécution du tool (via `_execute_ast_tool` qui
           appelle `run_controlled`)
        4. Consommation de force_ast_error si actif

    RESPONSABILITÉ DU PARALLÉLISME
    -----------------------------
    C'est CE module (via `_execute_ast_tool`) qui acquiert
    le sémaphore, au niveau dispatcher. Les pré-conditions et
    le tool lui-même ne doivent PAS l'acquérir.
    """
    tool, error = resolve_ast_edit_tool(orch)
    if error is not None:
        return set_last_result(ctx, error)

    # Ajout du contexte au tool (compat legacy)
    if hasattr(tool, "context"):
        tool.context = ctx

    force_ast_error = bool(getattr(ctx, "force_ast_error", False))

    params = prepare_ast_params(step)

    if params["operation"] == "rename_symbol":
        target = params["target"]
        if isinstance(target, dict):
            logger.debug(
                f"🔧 [DISPATCHER] Rename: {target.get('symbol')} "
                f"-> {target.get('new_name')}"
            )

    result = await _execute_ast_tool(orch, tool, params)

    # Vérifier si le résultat est un dict d'erreur
    if isinstance(result, dict) and "error" in result:
        return set_last_result(
            ctx,
            {
                "success": False,
                "error": _extract_error_message(result),
                "error_type": "ast_edit_failed",
            },
        )

    if force_ast_error:
        error_result = _consume_force_ast_error(ctx, result)
        return set_last_result(ctx, error_result)

    return set_last_result(ctx, result)


__all__ = ["dispatch_ast_edit"]
