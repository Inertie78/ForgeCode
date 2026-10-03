# tools/patch/apply_patch/temp_writer.py

from __future__ import annotations

import os
import tempfile

from forgecode.core.logger import LoggerManager

from .constants import (
    LOG_TOOL_NAME,
    PATCH_TEMP_PREFIX,
    PATCH_TEMP_SUFFIX,
)
from .normalizer import normalize_patch


logger = LoggerManager.get_logger(__name__)


def write_temp_patch(patch: str) -> str:
    """
    Écrit un patch normalisé dans un fichier temporaire.

    Returns:
        Chemin du fichier temporaire.

    Raises:
        OSError: si l'écriture échoue.
    """
    patch = normalize_patch(patch)

    fd, temp_path = tempfile.mkstemp(
        prefix=PATCH_TEMP_PREFIX,
        suffix=PATCH_TEMP_SUFFIX,
        text=True,
    )

    try:
        with os.fdopen(
            fd,
            "w",
            encoding="utf-8",
            newline="\n",
        ) as handle:
            handle.write(patch)

    except Exception:
        try:
            os.unlink(temp_path)
        except OSError:
            pass
        raise

    logger.debug(
        "🔧 [%s] Patch written to temp file: %s",
        LOG_TOOL_NAME,
        temp_path,
    )

    return temp_path


def cleanup_temp(temp_path: str | None) -> None:
    """Supprime le fichier temporaire s'il existe."""
    if temp_path is None:
        return

    try:
        os.unlink(temp_path)
        logger.debug(
            "🔧 [%s] Temp file deleted: %s",
            LOG_TOOL_NAME,
            temp_path,
        )

    except FileNotFoundError:
        pass

    except OSError as exc:
        logger.warning(
            "⚠️ [%s] Failed to delete temp file %s: %s",
            LOG_TOOL_NAME,
            temp_path,
            exc,
        )
