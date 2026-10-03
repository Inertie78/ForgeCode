# tools/ast/tool/operation_executor.py

from __future__ import annotations

from pathlib import Path
from typing import Any

from forgecode.tools.ast.operations import ASTOperations

from .code_mapper.mapper import code_mapper as code_mapper_fn
from .operations_dispatch import build_dispatch


def _resolve_code_mapper_path(
    target: dict[str, Any],
    context: Any,
) -> tuple[str, dict[str, Any]]:
    """
    Résout le chemin pour code_mapper et met à jour target si besoin.
    Retourne (path_str, target).
    """
    path = target.get("path", ".")

    if isinstance(path, str) and path:
        path_obj = Path(path)
        if path_obj.exists():
            return str(path_obj), target

    # Essayer via le workspace
    if context is not None:
        workspace_root = getattr(context, "workspace_root", ".")
        full_path = Path(workspace_root) / str(path)
        if full_path.exists():
            target = {**target, "path": str(full_path)}
            return str(full_path), target

    return str(path), target


def _handle_code_mapper(
    target: dict[str, Any],
    context: Any,
    logger,
) -> Any:
    """Gestion spécifique de l'opération code_mapper."""
    try:
        path_str, _ = _resolve_code_mapper_path(target, context)
        logger.info("🔍 [ASTEditTool] code_mapper on path: %s", path_str)
        return code_mapper_fn(path_str, logger)
    except Exception as exc:
        logger.exception("💥 [ASTEditTool] code_mapper failed: %s", exc)
        return {"error": str(exc), "modified": False}


def execute_operation(
    ops: ASTOperations,
    operation: str,
    old_code: str,
    target: dict[str, Any],
    code: str | None,
    extra: dict[str, Any],
    *,
    extract_functions_fn,
    find_symbol_fn,
    context: Any,
    logger,
):
    """
    Exécute une opération AST.

    Note : `code_mapper` est géré en amont par `_core.ASTEditTool`.
    """
    try:
        dispatch = build_dispatch(ops, extract_functions_fn, find_symbol_fn)
        #                    ↑ 2 args, plus 3
        if operation not in dispatch:
            return {"error": f"Unknown operation: {operation}"}

        logger.debug(
            "🔧 [ASTEditTool] _execute_operation: operation=%s, target=%s, code=%r",
            operation,
            target,
            code,
        )

        if operation == "replace_body":
            body = code or target.get("new_body", "")
            logger.debug(
                "🔧 [ASTEditTool] replace_body: body extrait = %r",
                body,
            )

        return dispatch[operation](old_code, target, code, extra)

    except Exception as exc:
        logger.exception("💥 [ASTEditTool] Operation failed: %s", exc)
        return {"error": f"AST operation failed: {exc}"}
