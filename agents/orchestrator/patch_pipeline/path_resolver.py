# agents/orchestrator/patch_pipeline/path_resolver.py

from __future__ import annotations

from pathlib import Path
from typing import Any

from forgecode.core.logger import LoggerManager

logger = LoggerManager.get_logger(__name__)


def resolve_workspace_path(ctx: Any, path: str) -> Path | None:
    """
    Résout un chemin de plan par rapport au workspace du contexte.

    Retourne None si le chemin est invalide ou sort du workspace.
    """
    if not isinstance(path, str):
        return None

    if not path.strip():
        return None

    raw_path = Path(path)

    if raw_path.is_absolute():
        return raw_path.resolve(strict=False)

    workspace_root = getattr(ctx, "workspace_root", None)

    if not workspace_root:
        return raw_path.resolve(strict=False)

    workspace = Path(workspace_root).resolve()

    # Si le premier segment est le nom du workspace, on le retire
    parts = raw_path.parts
    if parts and parts[0] == workspace.name:
        raw_path = Path(*parts[1:])

    resolved = (workspace / raw_path).resolve(strict=False)

    try:
        resolved.relative_to(workspace)
    except ValueError:
        logger.error(
            "🚨 [PatchPipeline] Path escapes workspace: %s",
            path,
        )
        return None

    return resolved
