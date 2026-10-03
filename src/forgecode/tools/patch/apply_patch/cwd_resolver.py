# tools/patch/apply_patch/cwd_resolver.py

from __future__ import annotations

from pathlib import Path
from typing import Any

from forgecode.core.logger import LoggerManager

from .constants import LOG_TOOL_NAME


logger = LoggerManager.get_logger(__name__)


def resolve_cwd(sandbox: Any | None, cwd: str) -> str | None:
    """
    Résout et valide le cwd dans la sandbox.

    Le cwd doit :
        - être sous la racine de la sandbox
        - exister
        - être un dossier

    Returns:
        Chemin absolu résolu, ou None si invalide.
    """
    if sandbox is None:
        logger.error(
            "🚨 [%s] Sandbox is not initialized",
            LOG_TOOL_NAME,
        )
        return None

    try:
        resolved = sandbox.resolve(cwd)
        resolved_path = Path(resolved).resolve()
        sandbox_root = Path(sandbox.root).resolve()

        resolved_path.relative_to(sandbox_root)

        if not resolved_path.exists():
            return None

        if not resolved_path.is_dir():
            return None

        return str(resolved_path)

    except Exception as exc:
        logger.error(
            "🚨 [%s] Sandbox path rejected: %s",
            LOG_TOOL_NAME,
            exc,
        )
        return None
