# agents/orchestrator/executor/verification/syntax_checker.py

"""
Vérification de la syntaxe des fichiers Python.

Responsabilité unique : parser les fichiers .py du workspace
pour détecter les erreurs de syntaxe.
"""

from __future__ import annotations

import ast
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

async def verify_fix_syntax(ctx: Any) -> bool:
    """
    Vérifie la syntaxe des fichiers Python modifiés.

    Parcourt tous les fichiers .py à la racine du workspace
    et tente de les parser avec ast.parse().

    Args:
        ctx: Contexte contenant workspace_root

    Returns:
        True si tous les fichiers sont valides
        False sinon
    """
    workspace_root = getattr(
        ctx,
        "workspace_root",
        DEFAULT_WORKSPACE_ROOT,
    )

    python_files = _collect_python_files(workspace_root)

    if not python_files:
        logger.debug(
            "🔧 [EXECUTOR] No Python files to verify in %s",
            workspace_root,
        )
        return True

    for path in python_files:
        if not _check_file_syntax(path):
            return False

    logger.debug(
        "🔧 [EXECUTOR] Syntax verification passed for %d files",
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


def _check_file_syntax(path: Path) -> bool:
    """
    Vérifie la syntaxe d'un fichier Python.

    Returns:
        True si valide, False sinon
    """
    try:
        content = path.read_text(encoding="utf-8")

    except (OSError, UnicodeDecodeError) as exc:
        logger.error(
            "🚨 [EXECUTOR] Error reading %s: %s",
            path.name,
            exc,
        )
        return False

    try:
        ast.parse(content)
        logger.debug(
            "🔧 [EXECUTOR] Syntax OK: %s",
            path.name,
        )
        return True

    except SyntaxError as exc:
        logger.error(
            "🚨 [EXECUTOR] Syntax error in %s: %s",
            path.name,
            exc,
        )
        return False
