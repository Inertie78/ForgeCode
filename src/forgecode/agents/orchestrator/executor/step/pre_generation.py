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

Règles de log :
    - Si le fichier a été supprimé par le step précédent → debug (normal)
    - Si le fichier va être créé par le step précédent → debug (normal)
    - Si le fichier devrait exister mais n'existe pas → warning (bug)
    - Si le path est un dossier → debug (normal pour summarize_project)
    - Si aucun file_path mais le plan a des éditions → warning (bug)
    - Si aucun file_path et pas d'éditions → debug (normal)
"""

from __future__ import annotations

import json
import os
from typing import Any

from forgecode.core.logger import LoggerManager

from .constants import PATCH_KEY, WORKSPACE_ROOT_DEFAULT

logger = LoggerManager.get_logger(__name__)

# Tools whose step deletes the target file. Pre-generation is
# meaningless for these: the file will not exist at review time.
_DELETE_TOOLS = frozenset({"delete_file", "delete", "remove", "rm"})


def _pre_generate_patch(
    ctx: Any,
    previous_step: dict[str, Any] | None = None,
) -> None:
    """Pré-génère un patch pour le reviewer.

    Args:
        ctx: Agent context.
        previous_step: The step executed BEFORE this review step.
            Used to determine whether the file was deleted/created,
            which drives the pre-generation decision. If None, we
            fall back to ctx.last_step (legacy behavior).
    """
    # Fallback to ctx.last_step if not provided
    if previous_step is None:
        previous_step = getattr(ctx, "last_step", {})

    prev_tool = (
        previous_step.get("tool")
        if isinstance(previous_step, dict)
        else None
    )
    prev_type = (
        previous_step.get("type")
        if isinstance(previous_step, dict)
        else None
    )

    # Case 1: previous step deleted the file (nothing to review)
    if prev_tool in _DELETE_TOOLS or prev_type == "delete":
        logger.debug(
            "🔍 [EXECUTOR] Skipping pre-generation (delete step)"
        )
        return

    file_path = _resolve_file_path(ctx)

    if not file_path:
        # Case 2: review with edits but no file_path → BUG
        if _plan_has_edits(ctx):
            logger.warning(
                "⚠️ [EXECUTOR] Review step has edits but no file_path. "
                "This is a bug: the edit tool did not return a path."
            )
        else:
            # Case 3: review with no edits → normal (auto-approved)
            logger.debug(
                "🔍 [EXECUTOR] No file_path (no-edit plan, auto-approved)"
            )
        return

    metadata = getattr(ctx, "metadata", None)

    if not isinstance(metadata, dict):
        return

    if metadata.get(PATCH_KEY):
        logger.debug(
            "🔍 [EXECUTOR] Patch already exists, not overwriting"
        )
        return

    _generate_patch_from_file(ctx, metadata, file_path, prev_type)


def _plan_has_edits(ctx: Any) -> bool:
    """Return True iff the current plan contains at least one edit step."""
    plan = getattr(ctx, "plan", None)
    if not isinstance(plan, dict):
        return False

    steps = plan.get("steps") or []
    if not isinstance(steps, list):
        return False

    for step in steps:
        if not isinstance(step, dict):
            continue
        step_type = str(step.get("type") or "").strip().lower()
        if step_type in {"edit", "ast_edit"}:
            return True

    return False


def _resolve_file_path(ctx: Any) -> str | None:
    """Résout le chemin du fichier à patcher.

    Cascade :
        1. ctx.last_step["path"]
        2. ctx.metadata["last_write_file"]["path"]
        3. ctx.metadata["patch"]["path"]
        4. ctx.last_result["path"] (JSON)
    """
    # 1. Depuis last_step
    last_step = getattr(ctx, "last_step", {})
    if isinstance(last_step, dict):
        file_path = last_step.get("path")
        if file_path:
            logger.debug(
                "🔍 [EXECUTOR] file_path from last_step: %s", file_path
            )
            return file_path

    # 2-3. Depuis metadata
    metadata = getattr(ctx, "metadata", None)
    if isinstance(metadata, dict):
        last_write = metadata.get("last_write_file")
        if isinstance(last_write, dict):
            file_path = last_write.get("path")
            if file_path:
                logger.debug(
                    "🔍 [EXECUTOR] file_path from last_write_file: %s",
                    file_path,
                )
                return file_path

        patch = metadata.get(PATCH_KEY)
        if isinstance(patch, dict):
            file_path = patch.get("path")
            if file_path:
                logger.debug(
                    "🔍 [EXECUTOR] file_path from existing patch: %s",
                    file_path,
                )
                return file_path

    # 4. Depuis last_result (JSON)
    return _resolve_from_last_result(ctx)


def _resolve_from_last_result(ctx: Any) -> str | None:
    """Cherche un file_path dans ctx.last_result."""
    last_result = getattr(ctx, "last_result", None)

    if not isinstance(last_result, str):
        return None

    try:
        data = json.loads(last_result)
    except (json.JSONDecodeError, TypeError):
        return None

    if not isinstance(data, dict):
        return None

    file_path = data.get("path") or data.get("file_path")
    if file_path:
        logger.debug(
            "🔍 [EXECUTOR] file_path from last_result: %s", file_path
        )
        return str(file_path)

    return None


def _generate_patch_from_file(
    ctx: Any,
    metadata: dict[str, Any],
    file_path: str,
    prev_type: str | None,
) -> None:
    """Lit un fichier et le stocke comme patch."""
    try:
        workspace_root = getattr(
            ctx, "workspace_root", WORKSPACE_ROOT_DEFAULT
        )
        full_path = os.path.join(workspace_root, file_path)

        logger.debug(
            "🔍 [EXECUTOR] Trying to read file: %s", full_path
        )

        # Directory: not a file to review (e.g. summarize_project)
        if os.path.isdir(full_path):
            logger.debug(
                "🔍 [EXECUTOR] Path is a directory (skipping): %s",
                full_path,
            )
            return

        # File does not exist
        if not os.path.exists(full_path):
            if prev_type == "delete":
                logger.debug(
                    "🔍 [EXECUTOR] File was deleted (skipping): %s",
                    full_path,
                )
            elif prev_type in {"edit", "ast_edit"}:
                logger.debug(
                    "🔍 [EXECUTOR] File not yet persisted after %s: %s",
                    prev_type,
                    full_path,
                )
            else:
                logger.warning(
                    "⚠️ [EXECUTOR] File missing for review "
                    "(unexpected): %s",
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

        logger.debug(
            "🔍 [EXECUTOR] Pre-generated patch for reviewer: "
            "%s (length: %d)",
            file_path,
            len(content),
        )

    except Exception as exc:  # noqa: BLE001
        logger.warning(
            "⚠️ [EXECUTOR] Could not pre-generate patch: %s", exc
        )


__all__ = [
    "_pre_generate_patch",
    "_resolve_file_path",
    "_resolve_from_last_result",
    "_generate_patch_from_file",
]
