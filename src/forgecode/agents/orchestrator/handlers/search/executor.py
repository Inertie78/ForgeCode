# agents/orchestrator/handlers/search/executor.py

"""
Exécution de la recherche via le tool.

Responsabilité unique : appeler le tool et gérer les exceptions.
"""

from __future__ import annotations

from typing import Any

from forgecode.core.logger import LoggerManager

from .constants import TIMELINE_KEY


logger = LoggerManager.get_logger(__name__)


# ---------------------------------------------------------------------------
# PUBLIC API
# ---------------------------------------------------------------------------

async def execute_search(
    tool: Any,
    args: dict[str, Any],
    meta: dict[str, Any],
) -> Any:
    """
    Exécute la recherche via le tool.

    Args:
        tool: Tool 'search_in_files'
        args: Arguments validés
        meta: Métadonnées à enrichir

    Returns:
        Le résultat brut du tool, ou une Exception si échec
    """
    try:
        result = await _run_tool(tool, args)
        _record_timeline(meta, args)
        return result

    except Exception as exc:
        logger.exception("💥 [SEARCH HANDLER] Error: %s", exc)
        return exc


# ---------------------------------------------------------------------------
# HELPERS
# ---------------------------------------------------------------------------

async def _run_tool(
    tool: Any,
    args: dict[str, Any],
) -> Any:
    """Appelle le tool avec les arguments."""
    return await tool.run(
        path=args["path"],
        query=args["query"],
        regex=args["regex"],
        max_results=args["max_results"],
    )


def _record_timeline(
    meta: dict[str, Any],
    args: dict[str, Any],
) -> None:
    """Ajoute une entrée à la timeline."""
    meta.setdefault(TIMELINE_KEY, []).append(
        f"[Search] Query '{args['query']}' in {args['path']}"
    )
