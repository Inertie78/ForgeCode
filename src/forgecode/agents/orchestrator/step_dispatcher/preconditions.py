# agents/orchestrator/step_dispatcher/preconditions.py

"""Vérifications de pré-conditions pour le dispatch ast_edit."""

from __future__ import annotations

from typing import Any


def resolve_ast_edit_tool(orch: Any) -> tuple[Any, dict[str, Any] | None]:
    """
    Résout le tool 'ast_edit' depuis orch.

    Retourne (tool, error_result). Si error_result est non-None,
    tool est None et il faut court-circuiter.
    """
    if orch is None:
        return None, {
            "success": False,
            "error": "Orchestrator is unavailable",
            "error_type": "orchestrator_unavailable",
        }

    tools = getattr(orch, "tools", None)

    if tools is None:
        return None, {
            "success": False,
            "error": "Orchestrator tools are unavailable",
            "error_type": "tools_unavailable",
        }

    try:
        tool = tools.get("ast_edit")
    except AttributeError:
        tool = None

    if tool is None:
        return None, {
            "success": False,
            "error": "Tool 'ast_edit' not found",
            "error_type": "tool_unavailable",
        }

    return tool, None


def prepare_ast_params(step: dict[str, Any]) -> dict[str, Any]:
    """
    Extrait et normalise les paramètres d'un step ast_edit.

    Applique le fix rename_symbol : si 'symbol' est absent mais
    'old_name' est présent, on renomme la clé.
    """
    path = step.get("path")
    language = step.get("language", "python")
    operation = step.get("operation")
    target = step.get("target", {})

    if operation == "rename_symbol" and isinstance(target, dict):
        if "symbol" not in target and "old_name" in target:
            target["symbol"] = target.pop("old_name")

    return {
        "path": path,
        "language": language,
        "operation": operation,
        "target": target,
    }


__all__ = ["resolve_ast_edit_tool", "prepare_ast_params"]
