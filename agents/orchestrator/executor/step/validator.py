# agents/orchestrator/executor/step/validator.py

"""
Validation du format d'un step.

Responsabilité unique : vérifier qu'un step possède
le format minimal attendu (dict).
"""

from __future__ import annotations

from typing import Any

from forgecode.core.logger import LoggerManager

from ..constants import (
    ERROR_TYPE_INVALID_STEP,
    META_ERRORS_DETECTED_KEY,
    META_TIMELINE_KEY,
)


# ---------------------------------------------------------------------------
# LOGGER
# ---------------------------------------------------------------------------

logger = LoggerManager.get_logger(__name__)


# ---------------------------------------------------------------------------
# PUBLIC API
# ---------------------------------------------------------------------------

def validate_step(
    step: Any,
    exec_ctx: Any,
) -> tuple[dict[str, Any], dict[str, Any]] | None:
    """
    Vérifie qu'un step possède le format minimal attendu.

    Args:
        step: Step à valider
        exec_ctx: ExecutionContext

    Returns:
        None si valide
        (result, meta) si invalide
    """
    if isinstance(step, dict):
        return None

    logger.error(
        "🚨 [EXECUTOR] Invalid step (not a dict): %r",
        step,
    )

    _record_invalid_step(step, exec_ctx)

    return (
        {
            "success": False,
            "error": "Invalid step format",
            "error_type": ERROR_TYPE_INVALID_STEP,
        },
        exec_ctx.meta,
    )


# ---------------------------------------------------------------------------
# HELPERS
# ---------------------------------------------------------------------------

def _record_invalid_step(
    step: Any,
    exec_ctx: Any,
) -> None:
    """Enregistre l'erreur dans les métadonnées."""
    exec_ctx.meta.setdefault(
        META_TIMELINE_KEY,
        [],
    ).append(
        "[Error] Invalid step "
        f"(not a dict): {step!r}"
    )

    exec_ctx.meta[META_ERRORS_DETECTED_KEY] = (
        int(
            exec_ctx.meta.get(
                META_ERRORS_DETECTED_KEY,
                0,
            )
        )
        + 1
    )
