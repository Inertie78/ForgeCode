# agents/orchestrator/patch_pipeline/applier/applier.py

from __future__ import annotations

from typing import Any

from forgecode.core.logger import LoggerManager

from .. import meta as meta_utils
from ..hasher import hash_file
from .result_interpreter import interpret_apply_result
from .validators import (
    normalize_or_fail,
    validate_preconditions,
    verify_source_hash,
    verify_target_hash,
)

logger = LoggerManager.get_logger(__name__)


async def _call_apply_tool(
    apply_tool: Any,
    patch: str,
    workspace: str,
    meta: dict[str, Any],
) -> Any | None:
    """Appelle apply_tool.run() en gérant les exceptions."""
    try:
        return await apply_tool.run(patch=patch, cwd=workspace)
    except Exception as exc:
        logger.exception(
            "💥 [PatchPipeline] Patch application failed: %s",
            exc,
        )
        meta_utils.set_error(meta, str(exc), "Patch application error")
        return None


async def apply_patch(
    apply_tool: Any,
    patch: str,
    ctx: Any,
    meta: dict[str, Any],
) -> bool:
    """
    Applique et vérifie un patch.

    Séquence :
        1. Valider les préconditions
        2. Normaliser les chemins du patch
        3. Vérifier le hash source
        4. Appeler apply_tool
        5. Interpréter le résultat
        6. Vérifier le hash cible
    """
    # 1. Préconditions
    workspace = validate_preconditions(patch, ctx, meta)
    if workspace is None:
        return False

    # 2. Normalisation des chemins
    normalized = normalize_or_fail(patch, workspace, meta)
    if normalized is None:
        return False
    patch = normalized

    # 3. Vérifier le hash source
    from pathlib import Path as _Path
    resolved_path = _Path(meta["resolved_path"]).resolve()

    if not verify_source_hash(
        resolved_path,
        meta.get("source_hash"),
        hash_file,
        meta,
    ):
        return False

    # 4. Appel du tool
    result = await _call_apply_tool(
        apply_tool,
        patch,
        str(workspace),
        meta,
    )
    if result is None and meta.get("last_error"):
        # _call_apply_tool a échoué avec exception
        return False

    # 5. Interpréter le résultat
    error = interpret_apply_result(result)
    if error:
        logger.error("🚨 [PatchPipeline] Patch application failed: %s", error)
        meta_utils.set_error(meta, error, "Patch application error")
        return False

    meta_utils.record(meta, "Patch applied")
    logger.info("🔍 [PatchPipeline] Patch applied")

    # 6. Vérifier le hash cible
    return verify_target_hash(
        resolved_path,
        meta.get("target_hash"),
        hash_file,
        meta,
    )
