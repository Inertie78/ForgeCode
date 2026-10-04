# agents/orchestrator/executor/step/pre_generation.py

"""Pré-génération de patch pour les steps review.

Responsabilité :
    - _pre_generate_patch       : point d'entrée, lit le fichier cible
      et le stocke dans metadata["patch"]
    - _resolve_file_path        : cascade pour trouver le chemin du fichier
    - _generate_patch_from_file : lecture + stockage dans metadata

Contrat :
    Le patch pré-généré sert au reviewer à décider s'il approuve
    ou rejette la modification proposée par le LLM.
"""

from __future__ import annotations

import json
import os
from typing import Any

from forgecode.core.logger import LoggerManager

from .constants import PATCH_KEY, WORKSPACE_ROOT_DEFAULT

logger = LoggerManager.get_logger(__name__)


def _pre_generate_patch(ctx: Any) -> None:
    """Pré-génère un patch pour le reviewer."""
    logger.info(
        "🔍 [EXECUTOR] REVIEW step detected - pre-generating patch"
    )

    file_path = _resolve_file_path(ctx)

    if not file_path:
        logger.warning(
            "⚠️ [EXECUTOR] No file_path found for pre-generation"
        )
        return

    metadata = getattr(ctx, "metadata", None)

    if not isinstance(metadata, dict):
        return

    if metadata.get(PATCH_KEY):
        logger.info(
            "🔍 [EXECUTOR] Patch already exists, not overwriting"
        )
        return

    _generate_patch_from_file(ctx, metadata, file_path)


def _resolve_file_path(ctx: Any) -> str | None:
    """
    Résout le chemin du fichier à patcher.

    Cascade :
        1. ctx.last_step["path"]
        2. ctx.metadata["last_write_file"]["path"]
        3. ctx.metadata["patch"]["path"]
        4. ctx.last_result["path"] (JSON)  ← NOUVEAU
    """
    # 1. Depuis last_step
    last_step = getattr(ctx, "last_step", {})

    if isinstance(last_step, dict):
        file_path = last_step.get("path")
        if file_path:
            logger.info(
                "🔍 [EXECUTOR] file_path from last_step: %s",
                file_path,
            )
            return file_path

    # 2-3. Depuis metadata
    metadata = getattr(ctx, "metadata", None)

    if isinstance(metadata, dict):
        last_write = metadata.get("last_write_file")

        if isinstance(last_write, dict):
            file_path = last_write.get("path")
            if file_path:
                logger.info(
                    "🔍 [EXECUTOR] file_path from last_write_file: %s",
                    file_path,
                )
                return file_path

        patch = metadata.get(PATCH_KEY)

        if isinstance(patch, dict):
            file_path = patch.get("path")
            if file_path:
                logger.info(
                    "🔍 [EXECUTOR] file_path from existing patch: %s",
                    file_path,
                )
                return file_path

    # 4. Depuis last_result (JSON)
    file_path = _resolve_from_last_result(ctx)
    if file_path:
        return file_path

    return None


def _resolve_from_last_result(ctx: Any) -> str | None:
    """
    Cherche un file_path dans ctx.last_result.

    Le dernier tool (write_file, read_file, edit_file) stocke son
    résultat sous forme de JSON string dans ctx.last_result. On y
    cherche une clé "path" (ou "file_path").

    Retourne None si last_result n'est pas un JSON exploitable.
    """
    last_result = getattr(ctx, "last_result", None)

    if not isinstance(last_result, str):
        return None

    try:
        data = json.loads(last_result)
    except (json.JSONDecodeError, TypeError):
        return None

    if not isinstance(data, dict):
        return None

    # Le tool write_file met la clé "path" dans son résultat
    file_path = data.get("path") or data.get("file_path")

    if file_path:
        logger.info(
            "🔍 [EXECUTOR] file_path from last_result: %s",
            file_path,
        )
        return str(file_path)

    return None


def _generate_patch_from_file(
    ctx: Any,
    metadata: dict[str, Any],
    file_path: str,
) -> None:
    """Lit un fichier et le stocke comme patch."""
    try:
        workspace_root = getattr(
            ctx,
            "workspace_root",
            WORKSPACE_ROOT_DEFAULT,
        )
        full_path = os.path.join(workspace_root, file_path)

        logger.info(
            "🔍 [EXECUTOR] Trying to read file: %s",
            full_path,
        )

        if not os.path.exists(full_path):
            logger.warning(
                "⚠️ [EXECUTOR] File does not exist: %s",
                full_path,
            )
            return

        with open(full_path, "r", encoding="utf-8") as f:
            content = f.read()

        metadata[PATCH_KEY] = {
            "path": file_path,
            "new_content": content,
            "type": "pre_review_patch",
        }

        logger.info(
            "🔍 [EXECUTOR] Pre-generated patch for reviewer: "
            "%s (length: %d)",
            file_path,
            len(content),
        )

    except Exception as exc:  # noqa: BLE001
        logger.warning(
            "⚠️ [EXECUTOR] Could not pre-generate patch: %s",
            exc,
        )


__all__ = [
    "_pre_generate_patch",
    "_resolve_file_path",
    "_resolve_from_last_result",
    "_generate_patch_from_file",
]
