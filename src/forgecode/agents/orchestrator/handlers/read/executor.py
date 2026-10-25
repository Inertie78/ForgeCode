# agents/orchestrator/handlers/read/executor.py

"""Exécution du tool ``read_file``.

Responsabilité unique : appeler le tool, gérer les exceptions, et
alimenter ``meta["last_read_content"]``.

Pourquoi ``last_read_content`` ici et pas dans ``BaseEditTool`` :
    ``read_file`` n'est pas un edit tool ; il a son propre handler.
    C'est donc ce handler qui doit enregistrer le contenu lu, afin que
    ``BaseEditTool._check_prior_read`` puisse exiger un ``read_file``
    préalable avant tout ``edit_file`` sur le même chemin.

Contrat :
    - ``read_file`` réussi (``result.success == True``) → le contenu
      est stocké dans ``meta["last_read_content"][path]``.
    - ``read_file`` échoué ou exception → aucune modification, la
      lecture est considérée comme non effectuée.
"""

from __future__ import annotations

from typing import Any

from forgecode.core.logger import LoggerManager

from forgecode.agents.orchestrator.meta_keys import (
    META_LAST_READ_CONTENT,
    META_TIMELINE,
)

from .constants import TIMELINE_FILE_READ_TEMPLATE


logger = LoggerManager.get_logger(__name__)

# ---------------------------------------------------------------------------
# PUBLIC API
# ---------------------------------------------------------------------------

async def execute_read_tool(
    tool: Any,
    path: str,
    meta: dict[str, Any],
) -> Any:
    """Exécute le tool ``read_file`` et enregistre le contenu lu.

    Args:
        tool: Le tool ``read_file``.
        path: Chemin du fichier à lire (relatif à la sandbox).
        meta: Métadonnées du plan (mutable, partagé entre les steps).

    Returns:
        Le ``ToolResult`` du tool, ou l'exception capturée. Dans les
        deux cas, ``meta["last_read_content"][path]`` est peuplé si et
        seulement si la lecture a réussi.
    """
    try:
        result = await tool.run(path=path)
    except Exception as exc:  # noqa: BLE001 — tool boundary
        logger.exception("💥 [READ HANDLER] Error: %s", exc)
        return exc

    _record_last_read(meta, path, result)
    _record_timeline(meta, path)
    return result


# ---------------------------------------------------------------------------
# HELPERS
# ---------------------------------------------------------------------------

def _record_last_read(
    meta: dict[str, Any],
    path: str,
    result: Any,
) -> None:
    """Peuple ``meta["last_read_content"]`` si la lecture a réussi.

    Ne fait rien si :
        - le résultat n'a pas d'attribut ``success`` (tool legacy),
        - ``success`` est falsy,
        - ``output`` est ``None``.

    Le contenu stocké est utilisé par ``BaseEditTool._check_prior_read``
    comme preuve qu'un ``edit_file`` est autorisé sur ce chemin.
    """
    if not getattr(result, "success", False):
        return

    content = getattr(result, "output", None)
    if content is None:
        return

    if not isinstance(path, str) or not path:
        return

    meta.setdefault(META_LAST_READ_CONTENT, {})[path] = content


def _record_timeline(
    meta: dict[str, Any],
    path: str,
) -> None:
    """Ajoute une entrée à la timeline."""
    meta.setdefault(META_TIMELINE, []).append(
        TIMELINE_FILE_READ_TEMPLATE.format(path=path)
    )
