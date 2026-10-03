# agents/orchestrator/handlers/ast_edit/executor.py

"""
Exécution du tool ast_edit.

Responsabilité unique : appeler le tool et gérer les exceptions.
"""

from __future__ import annotations

from typing import Any

from forgecode.core.logger import LoggerManager

from .args_extractor import AstEditArgs
from .constants import (
    META_TIMELINE_KEY,
    TIMELINE_AST_EDIT_TEMPLATE,
)


logger = LoggerManager.get_logger(__name__)


# ---------------------------------------------------------------------------
# PUBLIC API
# ---------------------------------------------------------------------------

async def execute_ast_tool(
    tool: Any,
    args: AstEditArgs,
    meta: dict[str, Any],
) -> Any:
    """
    Exécute le tool ast_edit.

    Args:
        tool: Tool 'ast_edit'
        args: Arguments typés
        meta: Métadonnées à enrichir

    Returns:
        Résultat du tool OU Exception
    """
    try:
        result = await tool.run(
            path=args["path"],
            language=args["language"],
            operation=args["operation"],
            target=args["target"],
        )

        _record_timeline(
            meta,
            args["operation"],
            args["path"],
        )

        return result

    except Exception as exc:
        logger.exception("💥 [AST EDIT HANDLER] Error: %s", exc)
        return exc


# ---------------------------------------------------------------------------
# HELPERS
# ---------------------------------------------------------------------------

def _record_timeline(
    meta: dict[str, Any],
    operation: str,
    path: str,
) -> None:
    """Ajoute une entrée à la timeline."""
    meta.setdefault(META_TIMELINE_KEY, []).append(
        TIMELINE_AST_EDIT_TEMPLATE.format(
            operation=operation,
            path=path,
        )
    )
