# agents/orchestrator/handlers/read/executor.py

"""
Exécution du tool read_file.

Responsabilité unique : appeler le tool et gérer les exceptions.
"""

from __future__ import annotations

from typing import Any

from forgecode.core.logger import LoggerManager

from .constants import (
    META_TIMELINE_KEY,
    TIMELINE_FILE_READ_TEMPLATE,
)


logger = LoggerManager.get_logger(__name__)


# ---------------------------------------------------------------------------
# PUBLIC API
# ---------------------------------------------------------------------------

async def execute_read_tool(
    tool: Any,
    path: str,
    meta: dict[str, Any],
) -> Any:
    """
    Exécute le tool read_file.

    Args:
        tool: Tool 'read_file'
        path: Chemin du fichier
        meta: Métadonnées à enrichir

    Returns:
        Résultat du tool OU Exception
    """
    try:
        result = await tool.run(path=path)
        _record_timeline(meta, path)
        return result

    except Exception as exc:
        logger.exception("💥 [READ HANDLER] Error: %s", exc)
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
        TIMELINE_FILE_READ_TEMPLATE.format(path=path)
    )
