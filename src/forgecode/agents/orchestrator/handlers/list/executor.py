# agents/orchestrator/handlers/list/executor.py

"""
Exécution du tool list_files.

Responsabilité unique : appeler le tool et gérer les exceptions.
"""

from __future__ import annotations

from typing import Any

from forgecode.core.logger import LoggerManager

from .args_extractor import ListArgs
from .constants import (
    META_TIMELINE_KEY,
    TIMELINE_FILES_LISTED_TEMPLATE,
)


logger = LoggerManager.get_logger(__name__)


# ---------------------------------------------------------------------------
# PUBLIC API
# ---------------------------------------------------------------------------

async def execute_list_tool(
    tool: Any,
    args: ListArgs,
    meta: dict[str, Any],
) -> Any:
    """
    Exécute le tool list_files.

    Args:
        tool: Tool 'list_files'
        args: Arguments typés
        meta: Métadonnées à enrichir

    Returns:
        Résultat du tool OU Exception
    """
    try:
        result = await tool.run(
            path=args["path"],
            max_depth=args["max_depth"],
            include_dirs=args["include_dirs"],
        )

        _record_timeline(meta, args["path"])
        return result

    except Exception as exc:
        logger.exception("💥 [LIST HANDLER] Error: %s", exc)
        return exc


# ---------------------------------------------------------------------------
# HELPERS
# ---------------------------------------------------------------------------

def _record_timeline(
    meta: dict[str, Any],
    path: str,
) -> None:
    """Ajoute une entrée à la timeline."""
    meta.setdefault(META_TIMELINE_KEY, []).append(
        TIMELINE_FILES_LISTED_TEMPLATE.format(path=path)
    )
