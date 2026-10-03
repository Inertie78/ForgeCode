# tools/ast/tool/operations_dispatch.py

from __future__ import annotations

from typing import Any, Callable

from forgecode.tools.ast.operations import ASTOperations


def _no_code(code: str | None) -> str:
    """Retourne une string vide si code est None."""
    return code or ""


def _target_body(target: dict[str, Any]) -> str:
    """Extrait new_body depuis target."""
    return target.get("new_body", "")


def build_dispatch(
    ops: ASTOperations,
    extract_functions_fn: Callable,
    find_symbol_fn: Callable,
) -> dict[str, Callable]:
    """
    Construit la table de dispatch des opérations AST.

    Chaque entrée est une lambda (old, target, code, extra) -> result.

    Note : `code_mapper` n'est PAS dans le dispatch — il est géré
    en amont par `_core.ASTEditTool._handle_code_mapper`.
    """
    return {
        "rename_symbol": lambda old, tgt, code, extra: ops.rename_symbol(old, tgt),
        "rename_function": lambda old, tgt, code, extra: ops.rename_function(old, tgt),
        "delete_function": lambda old, tgt, code, extra: ops.delete_function(old, tgt),
        "insert_code": lambda old, tgt, code, extra: ops.insert_code(
            old, tgt, _no_code(code)
        ),
        "insert_after": lambda old, tgt, code, extra: ops.insert_after(
            old, tgt, _no_code(code)
        ),
        "replace_body": lambda old, tgt, code, extra: ops.replace_function_body(
            old, tgt, code or _target_body(tgt)
        ),
        "replace_return_value": lambda old, tgt, code, extra: ops.replace_return_value(
            old, tgt
        ),
        "insert_import": lambda old, tgt, code, extra: ops.insert_import(old, tgt),
        "remove_import": lambda old, tgt, code, extra: ops.remove_import(old, tgt),
        "replace_assignment": lambda old, tgt, code, extra: ops.replace_assignment(
            old, tgt
        ),
        # --- Opérations de lecture ---
        "extract_functions": lambda old, tgt, code, extra: extract_functions_fn(
            old, tgt
        ),
        "find_symbol": lambda old, tgt, code, extra: find_symbol_fn(old, tgt),
    }
