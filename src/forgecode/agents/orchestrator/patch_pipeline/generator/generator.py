# agents/orchestrator/patch_pipeline/generator/generator.py

"""Patch generation + validation for the patch pipeline.

Responsibilities:
    1. Invoke the generation tool (with crash protection).
    2. Validate the tool result (success, hashes, patch).
    3. Sanitize the patch (Markdown fences, language).
    4. Normalize the paths.
    5. Record the result in ``meta``.

NOTE: The fallback logic (when the LLM produces a fragment) is
handled by the generation tool itself (``generate_patch_from_instructions``).
This module stays simple: it calls the tool, validates the result,
and returns the patch. No fallback here.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from forgecode.core.logger import LoggerManager

from .. import meta as meta_utils
from ..patch_normalizer import normalize_patch_paths
from .extractor import extract_patch_and_hashes, validate_generation_result
from .sanitizer import sanitize_patch

logger = LoggerManager.get_logger(__name__)


# ---------------------------------------------------------------------------
# HELPERS
# ---------------------------------------------------------------------------


async def _run_generation_tool(
    gen_tool: Any,
    args: dict[str, Any],
    meta: dict[str, Any],
) -> Any | None:
    """Run the generation tool, returning None on crash.

    Args:
        gen_tool: Generation tool (must have ``run(**args)``).
        args: Tool arguments.
        meta: Pipeline metadata (mutated in place on error).

    Returns:
        Tool result, or None on crash.
    """
    try:
        return await gen_tool.run(**args)
    except Exception as exc:  # noqa: BLE001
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
    """Validate and clean source_hash / target_hash.

    Returns:
        (source_hash, target_hash) on success, None on error.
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
    """Normalize the patch paths, returning None on error."""
    try:
        return normalize_patch_paths(patch, workspace_root)
    except Exception as exc:  # noqa: BLE001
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


# ---------------------------------------------------------------------------
# PUBLIC API
# ---------------------------------------------------------------------------


async def generate_patch(
    gen_tool: Any,
    args: dict[str, Any],
    meta: dict[str, Any],
    workspace_root: str | Path | None = None,
) -> str | None:
    """Generate a patch and validate its integrity.

    Args:
        gen_tool: Generation tool (must have ``run(**args)``).
        args: Tool arguments (path, instructions, language, ...).
        meta: Pipeline metadata (mutated in place).
        workspace_root: Workspace root for path normalization.

    Returns:
        Normalized patch string, or None on failure.
    """
    gen = await _run_generation_tool(gen_tool, args, meta)
    if gen is None:
        return None

    # Validate success=False
    error = validate_generation_result(gen)
    if error:
        logger.error("🚨 [PatchPipeline] %s", error)
        meta_utils.set_error(meta, error, "Patch generation error")
        return None

    # Extract patch + hashes
    patch, source_hash, target_hash = extract_patch_and_hashes(gen)

    # Sanitize (Markdown fences, language)
    if isinstance(patch, str) and patch:
        patch = sanitize_patch(patch)

    # Verify patch is not empty
    if not isinstance(patch, str) or not patch.strip():
        error = "Patch generation returned an empty patch"
        logger.warning("⚠️ [PatchPipeline] %s", error)
        meta_utils.set_error(meta, error, "No patch generated")
        return None

    # Validate hashes
    validated = _validate_hashes(patch, source_hash, target_hash, meta)
    if validated is None:
        return None
    source_hash, target_hash = validated

    meta["source_hash"] = source_hash
    meta["target_hash"] = target_hash

    # Normalize paths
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


__all__ = ["generate_patch"]
