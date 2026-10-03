# agents/orchestrator/executor/verification/files_checker.py

"""
Vérification de la présence de fichiers dans le workspace.

Responsabilité unique : vérifier qu'il existe au moins
un fichier Python dans le workspace après l'application
d'un fix.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from forgecode.core.logger import LoggerManager


# ---------------------------------------------------------------------------
# LOGGER
# ---------------------------------------------------------------------------

logger = LoggerManager.get_logger(__name__)


# ---------------------------------------------------------------------------
# CONSTANTS
# ---------------------------------------------------------------------------

DEFAULT_WORKSPACE_ROOT: str = "workspace"
PYTHON_GLOB_PATTERN: str = "*.py"


# ---------------------------------------------------------------------------
# PUBLIC API
# ---------------------------------------------------------------------------

async def verify_fix_files(ctx: Any) -> bool:
    """
    Vérifie que les fichiers essentiels existent.

    Contrôle générique : au moins un fichier Python
    doit être présent dans le workspace.

    Args:
        ctx: Contexte contenant workspace_root

    Returns:
        True si au moins un fichier Python existe
        False sinon
    """
    workspace_root = getattr(
        ctx,
        "workspace_root",
        DEFAULT_WORKSPACE_ROOT,
    )

    python_files = _collect_python_files(workspace_root)

    if not python_files:
        logger.warning(
            "⚠️ [EXECUTOR] No Python files found in workspace"
        )
        return False

    logger.info(
        "🔍 [EXECUTOR] Found %d Python files in workspace",
        len(python_files),
    )

    return True


# ---------------------------------------------------------------------------
# HELPERS
# ---------------------------------------------------------------------------

def _collect_python_files(
    workspace_root: str,
) -> list[Path]:
    """Collecte les fichiers Python du workspace."""
    try:
        root = Path(workspace_root)

        if not root.exists():
            logger.warning(
                "⚠️ [EXECUTOR] Workspace does not exist: %s",
                workspace_root,
            )
            return []

        return list(root.glob(PYTHON_GLOB_PATTERN))

    except (OSError, ValueError) as exc:
        logger.error(
            "🚨 [EXECUTOR] Could not scan workspace: %s",
            exc,
        )
        return []
