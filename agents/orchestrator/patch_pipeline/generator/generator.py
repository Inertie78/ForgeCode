# agents/orchestrator/patch_pipeline/generator/generator.py

from __future__ import annotations

from pathlib import Path
from typing import Any

from forgecode.core.logger import LoggerManager

from .. import meta as meta_utils
from ..patch_normalizer import normalize_patch_paths
from .extractor import extract_patch_and_hashes, validate_generation_result
from .sanitizer import sanitize_patch

logger = LoggerManager.get_logger(__name__)


async def _run_generation_tool(
    gen_tool: Any,
    args: dict[str, Any],
    meta: dict[str, Any],
) -> Any | None:
    """Exécute le tool de génération. Retourne None si crash."""
    try:
        return await gen_tool.run(**args)
    except Exception as exc:
        logger.exception(
            "💥 [PatchPipeline] Patch generation failed: %s",
            exc,
        )
        meta_utils.set_error(meta, str(exc), "Patch generation error")
        return None


def _validate_hashes(
    patch: str,
    source_hash: Any,
    target_hash: Any,
    meta: dict[str, Any],
) -> tuple[str, str] | None:
    """
    Valide et nettoie source_hash / target_hash.
    Retourne (source_hash, target_hash) ou None en cas d'erreur.
    """
    if not source_hash:
        logger.error(
            "🚨 [PatchPipeline] Generated patch does not contain source_hash"
        )
        meta_utils.set_error(
            meta,
            "Generated patch does not contain source_hash",
            "Source hash missing",
        )
        return None

    if not target_hash:
        logger.error(
            "🚨 [PatchPipeline] Generated patch does not contain target_hash"
        )
        meta_utils.set_error(
            meta,
            "Generated patch does not contain target_hash",
            "Target hash missing",
        )
        return None

    source_hash = str(source_hash).strip()
    target_hash = str(target_hash).strip()

    if not source_hash:
        meta_utils.set_error(
            meta,
            "Generated patch contains an empty source_hash",
            "Source hash missing",
        )
        return None

    if not target_hash:
        meta_utils.set_error(
            meta,
            "Generated patch contains an empty target_hash",
            "Target hash missing",
        )
        return None

    return source_hash, target_hash


def _normalize_or_fail(
    patch: str,
    workspace_root: str | Path | None,
    meta: dict[str, Any],
) -> str | None:
    """Normalise les chemins du patch. Retourne None si erreur."""
    try:
        return normalize_patch_paths(patch, workspace_root)
    except Exception as exc:
        logger.error(
            "🚨 [PatchPipeline] Patch path normalization failed: %s",
            exc,
        )
        meta_utils.set_error(
            meta,
            str(exc),
            "Patch path validation failed",
        )
        return None


async def generate_patch(
    gen_tool: Any,
    args: dict[str, Any],
    meta: dict[str, Any],
    workspace_root: str | Path | None = None,
) -> str | None:
    """
    Génère un patch via le tool de génération et valide son intégrité.

    Retourne le patch normalisé ou None en cas d'échec.
    """
    gen = await _run_generation_tool(gen_tool, args, meta)
    if gen is None:
        return None

    # Vérifier success=False
    error = validate_generation_result(gen)
    if error:
        logger.error("🚨 [PatchPipeline] %s", error)
        meta_utils.set_error(meta, error, "Patch generation error")
        return None

    # Extraire patch + hashes
    patch, source_hash, target_hash = extract_patch_and_hashes(gen)

    # Sanitize (fences markdown, langage)
    if isinstance(patch, str) and patch:
        patch = sanitize_patch(patch)

    # Vérifier que le patch n'est pas vide
    if not isinstance(patch, str) or not patch.strip():
        error = "Patch generation returned an empty patch"
        logger.warning("⚠️ [PatchPipeline] %s", error)
        meta_utils.set_error(meta, error, "No patch generated")
        return None

    # Valider les hashes
    validated = _validate_hashes(patch, source_hash, target_hash, meta)
    if validated is None:
        return None
    source_hash, target_hash = validated

    meta["source_hash"] = source_hash
    meta["target_hash"] = target_hash

    # Normaliser les chemins
    normalized = _normalize_or_fail(patch, workspace_root, meta)
    if normalized is None:
        return None
    patch = normalized

    meta["patches"].append(patch)
    meta_utils.record(meta, "Patch generated")

    logger.info("🔍 [PatchPipeline] Patch generated")
    logger.debug("🔧 [PatchPipeline] Source hash: %s", source_hash)
    logger.debug("🔧 [PatchPipeline] Target hash: %s", target_hash)

    return patch
