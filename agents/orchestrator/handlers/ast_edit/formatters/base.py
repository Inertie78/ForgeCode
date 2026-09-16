# agents/orchestrator/handlers/ast_edit/formatters/base.py

"""
Helpers de base pour les formatters AST_EDIT.

Responsabilité unique : factoriser la construction JSON
commune à tous les formatters.
"""

from __future__ import annotations

import json
from typing import Any


# ---------------------------------------------------------------------------
# PUBLIC API
# ---------------------------------------------------------------------------

def build_success_json(
    output: Any,
    operation: str,
    path: str,
    formatted: str | None = None,
) -> str:
    """
    Construit un JSON de succès standardisé.

    Args:
        output: Résultat brut
        operation: Opération effectuée
        path: Chemin du fichier
        formatted: Message formaté (optionnel)

    Returns:
        JSON encodé
    """
    data: dict[str, Any] = {
        "success": True,
        "result": output,
        "operation": operation,
        "path": path,
    }

    if formatted is not None:
        data["formatted"] = formatted

    return json.dumps(data, ensure_ascii=False)


def build_failure_json(
    error: str | None,
    operation: str,
    path: str,
) -> str:
    """Construit un JSON d'échec."""
    return json.dumps(
        {
            "success": False,
            "error": error,
            "operation": operation,
            "path": path,
        },
        ensure_ascii=False,
    )


def build_legacy_json(
    result: Any,
    operation: str,
    path: str,
) -> str:
    """Construit un JSON pour un résultat legacy."""
    return json.dumps(
        {
            "success": True,
            "result": result,
            "operation": operation,
            "path": path,
        },
        ensure_ascii=False,
    )
