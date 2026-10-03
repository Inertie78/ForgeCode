# agents/orchestrator/handlers/ast_edit/formatters/dispatcher.py

"""
Dispatcher des formatters selon l'opération.

Responsabilité unique : router vers le bon formatter.
"""

from __future__ import annotations

from typing import Any

from ..constants import (
    OP_CODE_MAPPER,
    OP_EXTRACT_FUNCTIONS,
    OP_FIND_SYMBOL,
    OP_RENAME_SYMBOL,
    OP_REPLACE_BODY,
)
from .base import build_success_json
from .code_mapper import format_code_mapper
from .extract_functions import format_extract_functions
from .find_symbol import format_find_symbol
from .rename_symbol import format_rename_symbol
from .replace_body import format_replace_body


# ---------------------------------------------------------------------------
# PUBLIC API
# ---------------------------------------------------------------------------

def format_success_output(
    output: Any,
    operation: str,
    path: str,
    target: dict[str, Any],
) -> str:
    """
    Route vers le bon formatter selon l'opération.

    Args:
        output: Résultat brut
        operation: Nom de l'opération
        path: Chemin du fichier
        target: Target du step

    Returns:
        JSON encodé
    """
    if operation == OP_EXTRACT_FUNCTIONS:
        return format_extract_functions(output, path, operation)

    if operation == OP_FIND_SYMBOL:
        return format_find_symbol(output, path, operation)

    if operation == OP_CODE_MAPPER:
        return format_code_mapper(output, path, operation)

    if operation == OP_RENAME_SYMBOL:
        return format_rename_symbol(
            output,
            path,
            operation,
            target,
        )

    if operation == OP_REPLACE_BODY:
        return format_replace_body(output, path, operation)

    # Opération inconnue : format générique
    return build_success_json(output, operation, path)
