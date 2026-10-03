# agents/orchestrator/patch_pipeline/diff_generator.py

from __future__ import annotations

import difflib
from pathlib import Path
from typing import Any

from forgecode.core.logger import LoggerManager

from . import meta as meta_utils

logger = LoggerManager.get_logger(__name__)


def _find_backup_path(
    backup_manager: Any,
    resolved_path: Path,
    original_path: str,
) -> Path | None:
    """Cherche un backup enregistré pour ce fichier."""
    backups = getattr(backup_manager, "backups", {})

    candidate = backups.get(str(resolved_path))
    if candidate is None:
        candidate = backups.get(original_path)

    if candidate is None:
        return None

    return Path(candidate)


def _read_lines(path: Path) -> list[str]:
    with path.open("r", encoding="utf-8") as file:
        return file.readlines()


def generate_diff(
    backup_manager: Any,
    path: str,
    meta: dict[str, Any],
) -> None:
    """
    Génère le diff entre le fichier sauvegardé et sa version actuelle.
    Le résultat est stocké dans meta["patch_diff"].
    """
    try:
        resolved_path = Path(path).resolve()

        backup_path = _find_backup_path(
            backup_manager,
            resolved_path,
            path,
        )

        if backup_path is None:
            raise FileNotFoundError(
                f"No backup registered for {resolved_path}"
            )

        if not backup_path.exists():
            raise FileNotFoundError(
                f"Backup does not exist: {backup_path}"
            )

        if not resolved_path.exists():
            raise FileNotFoundError(
                f"Patched file does not exist: {resolved_path}"
            )

        old = _read_lines(backup_path)
        new = _read_lines(resolved_path)

        diff = "".join(
            difflib.unified_diff(
                old,
                new,
                fromfile=str(resolved_path),
                tofile=str(resolved_path),
            )
        )

        meta["patch_diff"] = diff
        meta_utils.record(meta, "Diff generated")

        logger.info("🔍 [PatchPipeline] Diff generated")

    except Exception as exc:
        meta["patch_diff"] = f"(diff error: {exc})"
        meta_utils.record(meta, "Diff error")
        logger.exception("💥 [PatchPipeline] Diff error: %s", exc)
