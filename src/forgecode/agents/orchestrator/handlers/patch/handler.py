# agents/orchestrator/handlers/patch/handler.py

"""
Handler PATCH - Orchestrateur principal.

Ce module orchestre les 5 étapes :
    1. Validation des args
    2. Récupération du ReviewerStrict
    3. Construction du pipeline
    4. Exécution
    5. Mise à jour meta + ctx
"""

from __future__ import annotations

from typing import Any

from forgecode.agents.core.base_agent import AgentContext

from .agent_provider import get_reviewer_strict_agent
from .args_validator import validate_patch_args
from .constants import (
    ERROR_PIPELINE_FAILED,
    META_TIMELINE_KEY,
    TIMELINE_INVALID_INSTRUCTIONS,
    TIMELINE_NO_PATH,
    TIMELINE_PIPELINE_CRASH_TEMPLATE,
)
from .executor import execute_patch_pipeline
from .meta_updater import update_after_pipeline
from .pipeline_factory import build_patch_pipeline
from .result_formatter import format_patch_result


# ---------------------------------------------------------------------------
# HANDLER
# ---------------------------------------------------------------------------

async def handle_patch(
    orch: Any,
    ctx: AgentContext,
    step: dict[str, Any],
    meta: dict[str, Any],
    backup_manager: Any,
) -> str:
    """
    Handler PATCH.

    Responsabilités :
        - générer un patch via le pipeline
        - appliquer le patch
        - reviewer strict
        - mettre à jour meta + ctx
    """
    # 1. Valider les args
    validation = validate_patch_args(step)

    if not validation.ok:
        _log_validation_error(meta, validation)
        return _build_error_json(validation.get_error())

    args = validation.args

    # 2. Récupérer le reviewer_strict
    reviewer_strict_agent = get_reviewer_strict_agent(orch)

    # 3. Construire le pipeline
    pipeline = build_patch_pipeline(
        orch,
        reviewer_strict_agent,
        backup_manager,
    )

    # 4. Exécuter
    pipeline_result = await execute_patch_pipeline(
        orch,
        pipeline,
        ctx,
        args.path,
        args.instructions,
    )

    if not pipeline_result.ok:
        _log_pipeline_crash(meta, pipeline_result.error)
        return _build_error_json(ERROR_PIPELINE_FAILED)

    # 5. Mettre à jour meta + ctx
    update_after_pipeline(
        ctx,
        meta,
        pipeline_result.result,
        pipeline_result.meta,
    )

    # 6. Retourner le résultat formaté
    return format_patch_result(pipeline_result.result)


# ---------------------------------------------------------------------------
# HELPERS
# ---------------------------------------------------------------------------

def _log_validation_error(
    meta: dict[str, Any],
    validation: Any,
) -> None:
    """Log l'erreur de validation."""
    if validation.error == "No path provided":
        meta.setdefault(META_TIMELINE_KEY, []).append(
            TIMELINE_NO_PATH
        )
    else:
        meta.setdefault(META_TIMELINE_KEY, []).append(
            TIMELINE_INVALID_INSTRUCTIONS
        )


def _log_pipeline_crash(
    meta: dict[str, Any],
    error: str | None,
) -> None:
    """Log le crash du pipeline."""
    meta.setdefault(META_TIMELINE_KEY, []).append(
        TIMELINE_PIPELINE_CRASH_TEMPLATE.format(
            error=error or "unknown",
        )
    )


def _build_error_json(message: str) -> str:
    """Construit un JSON d'erreur."""
    import json
    return json.dumps(
        {"error": message},
        ensure_ascii=False,
    )
