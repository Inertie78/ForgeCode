# agents/orchestrator/handlers/ast_edit/result_formatter.py

"""
Formatage principal du résultat AST_EDIT.

Responsabilité unique : orchestrer le formatage selon
le type de résultat (Exception, legacy, success, failure).
"""

from __future__ import annotations

from typing import Any

from .args_extractor import AstEditArgs
from .error_builder import build_error_json
from .formatters.base import (
    build_failure_json,
    build_legacy_json,
)
from .formatters.dispatcher import format_success_output


# ---------------------------------------------------------------------------
# PUBLIC API
# ---------------------------------------------------------------------------

def format_ast_result(
    result: Any,
    args: AstEditArgs,
) -> str:
    """
    Formate le résultat de ast_edit.

    Gère 4 cas :
        1. Exception
        2. Résultat legacy (sans 'success')
        3. Résultat success=False
        4. Résultat success=True

    Args:
        result: Résultat brut
        args: Arguments du step

    Returns:
        JSON encodé
    """
    path = args["path"]
    operation = args["operation"]
    target = args["target"]

    # Cas 1 : Exception
    if isinstance(result, Exception):
        return build_error_json(
            str(result),
            operation=operation,
            path=path,
        )

    # Cas 2 : Legacy (pas d'attribut success)
    if not hasattr(result, "success"):
        return build_legacy_json(result, operation, path)

    # Cas 3 : Échec
    if not result.success:
        return build_failure_json(
            result.error,
            operation,
            path,
        )

    # Cas 4 : Succès
    return format_success_output(
        result.output,
        operation,
        path,
        target,
    )
