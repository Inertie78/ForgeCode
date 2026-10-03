# agents/orchestrator/patch_pipeline/applier/validators.py

from __future__ import annotations

from pathlib import Path
from typing import Any

from forgecode.core.logger import LoggerManager

from .. import meta as meta_utils
from ..patch_normalizer import normalize_patch_paths

logger = LoggerManager.get_logger(__name__)


def _fail(meta: dict[str, Any], error: str, timeline: str) -> None:
    """Enregistre une erreur et ajoute une entrée timeline."""
    logger.error("🚨 [PatchPipeline] %s", error)
    meta_utils.set_error(meta, error, timeline)


def validate_preconditions(
    patch: str,
    ctx: Any,
    meta: dict[str, Any],
) -> Path | None:
    """
    Valide les préconditions avant d'appliquer un patch :
    - patch non vide
    - workspace_root présent
    - resolved_path présent et fichier existant
    - source_hash et target_hash présents

    Retourne le workspace résolu, ou None si échec.
    """
    if not isinstance(patch, str) or not patch.strip():
        _fail(meta, "Empty patch", "Patch application error")
        return None

    workspace_root = getattr(ctx, "workspace_root", None)
    if not workspace_root:
        _fail(
            meta,
            "Workspace root is not configured",
            "Patch application error",
        )
        return None

    resolved_workspace = Path(workspace_root).resolve()

    resolved_path = meta.get("resolved_path")
    if not resolved_path:
        _fail(
            meta,
            "Resolved target path is missing",
            "Patch application error",
        )
        return None

    resolved_path_obj = Path(resolved_path).resolve()
    if not resolved_path_obj.is_file():
        _fail(
            meta,
            f"Target file does not exist: {resolved_path_obj}",
            "Target file not found",
        )
        return None

    source_hash = meta.get("source_hash")
    if not source_hash:
        _fail(
            meta,
            "Cannot apply patch: source_hash is missing",
            "Source hash missing",
        )
        return None

    target_hash = meta.get("target_hash")
    if not target_hash:
        _fail(
            meta,
            "Cannot apply patch: target_hash is missing",
            "Target hash missing",
        )
        return None

    return resolved_workspace


def verify_source_hash(
    resolved_path: Path,
    expected_source_hash: Any,
    hash_fn,
    meta: dict[str, Any],
) -> bool:
    """
    Vérifie que le hash actuel du fichier correspond à source_hash.
    """
    try:
        actual = hash_fn(resolved_path)
    except Exception as exc:
        _fail(
            meta,
            f"Unable to hash source file before patch: {exc}",
            "Source hash failed",
        )
        return False

    meta["actual_source_hash"] = actual

    if actual != str(expected_source_hash):
        _fail(
            meta,
            (
                f"Source file changed after patch generation. "
                f"expected={expected_source_hash}, actual={actual}"
            ),
            "Source changed before apply",
        )
        return False

    meta_utils.record(meta, "Source hash verified")
    logger.debug("🔧 [PatchPipeline] Source hash verified")
    return True


def verify_target_hash(
    resolved_path: Path,
    expected_target_hash: Any,
    hash_fn,
    meta: dict[str, Any],
) -> bool:
    """
    Vérifie que le hash du fichier après patch correspond à target_hash.
    """
    try:
        actual = hash_fn(resolved_path)
    except Exception as exc:
        _fail(
            meta,
            f"Unable to verify patched file: {exc}",
            "Post-apply verification failed",
        )
        return False

    meta["actual_target_hash"] = actual

    if actual != str(expected_target_hash):
        _fail(
            meta,
            (
                f"Patched file does not match expected content. "
                f"expected={expected_target_hash}, actual={actual}"
            ),
            "Post-apply verification failed",
        )
        return False

    meta_utils.record(meta, "Post-apply verification passed")
    logger.info("🔍 [PatchPipeline] Post-apply verification passed")
    return True


def normalize_or_fail(
    patch: str,
    workspace: Path,
    meta: dict[str, Any],
) -> str | None:
    """Normalise les chemins du patch. Retourne None si erreur."""
    try:
        return normalize_patch_paths(patch, workspace)
    except Exception as exc:
        _fail(
            meta,
            f"Invalid patch paths: {exc}",
            "Patch path validation failed",
        )
        return None
