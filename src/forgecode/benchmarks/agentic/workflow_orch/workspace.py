# benchmarks/agentic/workflow_orch/workspace.py

"""Gestion du workspace : écriture initiale, snapshot, cleanup."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from forgecode.core.logger import LoggerManager


logger = LoggerManager.get_logger(__name__)


def _write_initial_files(
    workspace: Path,
    task: dict[str, Any],
) -> None:
    """
    Écrit les fichiers initiaux dans le workspace.

    Deux modes supportés :
        - initial_code : mono-fichier (rétrocompat) → solution.py
        - initial_files : multi-fichiers → {rel_path: content}

    Les chemins sont validés : refus des évasions hors workspace.
    """
    initial_code = task.get("initial_code")
    has_initial_files = bool(task.get("initial_files"))
    if initial_code is not None and not has_initial_files:
        (workspace / "solution.py").write_text(
            initial_code or "# TODO: implement\n",
            encoding="utf-8",
        )

    initial_files = task.get("initial_files") or {}
    if not isinstance(initial_files, dict):
        return

    workspace_resolved = workspace.resolve()
    for rel_path, content in initial_files.items():
        if not isinstance(rel_path, str) or not isinstance(content, str):
            logger.warning("Invalid initial_files entry: %r", rel_path)
            continue

        target = (workspace / rel_path).resolve()
        if not str(target).startswith(str(workspace_resolved)):
            logger.warning(
                "Rejecting path outside workspace: %s", rel_path
            )
            continue

        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content, encoding="utf-8")

        logger.debug(
            "Wrote initial file: %s (%d bytes)", rel_path, len(content)
        )


def _snapshot_files(workspace: Path) -> set[Path]:
    """Retourne l'ensemble des fichiers présents à la racine du workspace."""
    if not workspace.exists():
        return set()
    return {p for p in workspace.iterdir() if p.is_file()}


def _cleanup_new_files(
    workspace: Path,
    files_before: set[Path],
) -> None:
    """Supprime les fichiers créés après le snapshot."""
    if not workspace.exists():
        return
    files_after = {p for p in workspace.iterdir() if p.is_file()}
    new_files = files_after - files_before
    for path in new_files:
        try:
            path.unlink()
            logger.info("Cleaned up: %s", path)
        except OSError as exc:
            logger.warning("Cannot clean up %s: %s", path, exc)
