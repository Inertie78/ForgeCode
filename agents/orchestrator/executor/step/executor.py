# agents/orchestrator/executor/step/executor.py

"""
Exécution d'un step via le dispatcher.

Responsabilité unique : orchestrer l'exécution d'un step
en déléguant toute la logique métier à des helpers.

Découpage :
    - _store_last_step           : stocker le step dans ctx
    - _log_context_before        : logging diagnostic
    - _handle_analysis_metadata  : stockage analysis
    - _pre_generate_patch        : pré-génération patch pour review
    - _deserialize_patch         : désérialisation JSON
    - _log_patch_after           : logging post-dispatch
    - _dispatch_step             : appel au dispatcher
"""

from __future__ import annotations

import json
import os
from typing import Any

from core.logger import LoggerManager

from ..constants import PATCH_PRODUCING_STEP_TYPES

# ---------------------------------------------------------------------------
# LOGGER
# ---------------------------------------------------------------------------

logger = LoggerManager.get_logger(__name__)


# ---------------------------------------------------------------------------
# CONSTANTS
# ---------------------------------------------------------------------------

STEP_TYPE_REVIEW: str = "review"
STEP_TYPE_ANALYSIS: str = "analysis"
PATCH_KEY: str = "patch"
WORKSPACE_ROOT_DEFAULT: str = "."


# ---------------------------------------------------------------------------
# PUBLIC API
# ---------------------------------------------------------------------------

async def execute_step(
    orch: Any,
    dispatcher: Any,
    ctx: Any,
    step: dict[str, Any],
    exec_ctx: Any,
) -> Any:
    """
    Exécute un step via le dispatcher.

    Args:
        orch: Orchestrateur
        dispatcher: StepDispatcher
        ctx: Contexte de l'agent
        step: Step à exécuter
        exec_ctx: ExecutionContext

    Returns:
        Le résultat du dispatcher
    """
    if not isinstance(step, dict):
        raise TypeError("step must be a dict")

    step_type = _normalize_step_type(step)

    _store_last_step(step, ctx)
    _log_context_before(step_type, ctx)
    _handle_analysis_metadata(step_type, step, ctx)

    if step_type == STEP_TYPE_REVIEW:
        _pre_generate_patch(ctx)

    result = await _dispatch_step(
        orch,
        dispatcher,
        ctx,
        step,
        exec_ctx,
    )

    _log_patch_after(step_type, ctx)

    return result


# ---------------------------------------------------------------------------
# HELPERS - STEP TYPE
# ---------------------------------------------------------------------------

def _normalize_step_type(step: dict[str, Any]) -> str:
    """Normalise le type du step."""
    return str(
        step.get("type") or "unknown"
    ).strip().lower()


def _store_last_step(
    step: dict[str, Any],
    ctx: Any,
) -> None:
    """Stocke le step courant dans le contexte."""
    if hasattr(ctx, "last_step"):
        ctx.last_step = step


# ---------------------------------------------------------------------------
# HELPERS - LOGGING BEFORE
# ---------------------------------------------------------------------------

def _log_context_before(
    step_type: str,
    ctx: Any,
) -> None:
    """Log l'état du contexte avant exécution.

    Ne vérifie metadata["patch"] que pour les steps dont le contrat
    l'exige (cf. PATCH_PRODUCING_STEP_TYPES). Les autres steps
    (list, read, write_file, finish, edit, ast_edit...) n'ont pas
    cette obligation et ne doivent pas générer de faux positifs.
    """

    logger.info(f"🔍 [EXECUTOR] STEP START: {step_type}")
    logger.info(
        "🔍 [EXECUTOR] ctx.last_step: %s",
        getattr(ctx, "last_step", "MISSING"),
    )
    logger.info(
        "🔍 [EXECUTOR] ctx.last_result: %s",
        str(getattr(ctx, "last_result", "MISSING"))[:200],
    )

    metadata = getattr(ctx, "metadata", None)
    if not isinstance(metadata, dict):
        logger.warning("⚠️ ctx.metadata is missing or not a dict")
        return

    logger.info(
        "🔍 [EXECUTOR] ctx.metadata keys: %s",
        list(metadata.keys()),
    )

    if step_type not in PATCH_PRODUCING_STEP_TYPES:
        return

    if PATCH_KEY not in metadata:
        logger.warning(
            "⚠️ [EXECUTOR] ctx.metadata has NO 'patch' key"
        )
        return

    patch = _deserialize_patch(metadata)
    _log_patch_content(patch)


def _deserialize_patch(
    metadata: dict[str, Any],
) -> Any:
    """Désérialise le patch s'il est stocké en string JSON."""
    patch = metadata.get(PATCH_KEY)

    if not isinstance(patch, str):
        return patch

    try:
        metadata[PATCH_KEY] = json.loads(patch)
        logger.info(
            "🔍 [EXECUTOR] Deserialized patch in execute_step"
        )
        return metadata[PATCH_KEY]

    except (json.JSONDecodeError, TypeError) as exc:
        logger.warning(
            "⚠️ [EXECUTOR] Could not deserialize patch: %s",
            exc,
        )
        return patch


def _log_patch_content(patch: Any) -> None:
    """Log le contenu d'un patch."""
    if not isinstance(patch, dict):
        logger.warning(
            "⚠️ [EXECUTOR] ctx.metadata.patch is not a dict: %s",
            type(patch),
        )
        return

    logger.info(
        "🔍 [EXECUTOR] ctx.metadata.patch keys: %s",
        list(patch.keys()),
    )
    logger.info(
        "🔍 [EXECUTOR] ctx.metadata.patch.path: %s",
        patch.get("path", "MISSING"),
    )

    if patch.get("new_content"):
        preview = str(patch["new_content"])[:200]
        logger.info(
            "🔍 [EXECUTOR] ctx.metadata.patch.new_content "
            "(preview): %s...",
            preview,
        )
    else:
        logger.warning(
            "⚠️ [EXECUTOR] ctx.metadata.patch has NO new_content"
        )


# ---------------------------------------------------------------------------
# HELPERS - ANALYSIS
# ---------------------------------------------------------------------------

def _handle_analysis_metadata(
    step_type: str,
    step: dict[str, Any],
    ctx: Any,
) -> None:
    """Stocke le contenu du step analysis dans les métadonnées."""
    if step_type != STEP_TYPE_ANALYSIS:
        return

    metadata = getattr(ctx, "metadata", None)

    if not isinstance(metadata, dict):
        return

    logger.info(
        "🔍 [EXECUTOR] ANALYSIS step detected - "
        "will store step_content in metadata"
    )

    analysis_metadata = metadata.setdefault("analysis", {})

    if not isinstance(analysis_metadata, dict):
        analysis_metadata = {}
        metadata["analysis"] = analysis_metadata

    content = step.get("content")
    analysis_metadata["step_content"] = content

    preview = str(content or "MISSING")[:100]
    logger.info(
        "🔍 [EXECUTOR] analysis.step_content = %s",
        preview,
    )


# ---------------------------------------------------------------------------
# HELPERS - PRE-GENERATE PATCH
# ---------------------------------------------------------------------------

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
    """Résout le chemin du fichier à patcher."""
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

    # 2. Depuis metadata.last_write_file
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

        # 3. Depuis metadata.patch
        patch = metadata.get(PATCH_KEY)

        if isinstance(patch, dict):
            file_path = patch.get("path")
            if file_path:
                logger.info(
                    "🔍 [EXECUTOR] file_path from existing patch: %s",
                    file_path,
                )
                return file_path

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

    except Exception as exc:
        logger.warning(
            "⚠️ [EXECUTOR] Could not pre-generate patch: %s",
            exc,
        )


# ---------------------------------------------------------------------------
# HELPERS - DISPATCH
# ---------------------------------------------------------------------------

async def _dispatch_step(
    orch: Any,
    dispatcher: Any,
    ctx: Any,
    step: dict[str, Any],
    exec_ctx: Any,
) -> Any:
    """Appelle le dispatcher."""
    step_type = _normalize_step_type(step)

    logger.info(
        "🔍 [EXECUTOR] DISPATCHING step: %s",
        step_type,
    )

    return await dispatcher.dispatch(
        orch,
        ctx,
        step,
        exec_ctx.meta,
        exec_ctx,
    )


# ---------------------------------------------------------------------------
# HELPERS - LOGGING AFTER
# ---------------------------------------------------------------------------

def _log_patch_after(
    step_type: str,
    ctx: Any,
) -> None:
    """Log l'état du patch après dispatch.

    Ne vérifie metadata["patch"] que pour les steps dont le contrat
    l'exige (cf. PATCH_PRODUCING_STEP_TYPES). Les autres steps
    (list, read, write_file, finish, edit, ast_edit...) n'ont pas
    cette obligation et ne doivent pas générer de faux positifs.
    """
    logger.info(
        "🔍 [EXECUTOR] After dispatch for %s",
        step_type,
    )

    metadata = getattr(ctx, "metadata", None)

    if not isinstance(metadata, dict):
        return

    logger.info(
        "🔍 [EXECUTOR] ctx.metadata keys after dispatch: %s",
        list(metadata.keys()),
    )

    if step_type not in PATCH_PRODUCING_STEP_TYPES:
        return

    if PATCH_KEY not in metadata:
        logger.warning(
            "⚠️ [EXECUTOR] patch LOST after dispatch!"
        )
        return

    patch = _deserialize_patch(metadata)

    if not isinstance(patch, dict):
        logger.warning(
            "⚠️ [EXECUTOR] patch is not a dict after dispatch"
        )
        return

    logger.info(
        "🔍 [EXECUTOR] patch still present after dispatch"
    )
    logger.info(
        "🔍 [EXECUTOR] patch.path: %s",
        patch.get("path", "MISSING"),
    )
