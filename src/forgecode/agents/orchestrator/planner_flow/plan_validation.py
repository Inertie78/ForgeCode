# agents/orchestrator/planner_flow/plan_validation.py

"""Validation structurelle d'un plan."""

from __future__ import annotations

from typing import Any

from forgecode.core.logger import LoggerManager

from .ast_enhancement import enhance_plan, get_valid_steps
from .steps_cleanup import deduplicate_file_actions

logger = LoggerManager.get_logger(__name__)


def invalid_plan_meta(msg: str) -> dict[str, Any]:
    """Retourne un meta minimal en cas d'erreur de plan."""
    return {
        "timeline": [msg],
        "patches": [],
        "reviews": [],
        "patch_diff": "",
        "tools_used": [],
        "last_tool": None,
    }


def validate_steps(plan: dict[str, Any]) -> bool:
    """Valide la structure des steps."""
    steps = plan.get("steps") or []

    return (
        isinstance(steps, list)
        and all(isinstance(step, dict) for step in steps)
    )


def prepare_plan(
    plan: dict[str, Any],
) -> tuple[dict[str, Any] | None, dict[str, Any] | None]:
    """
    Prépare et valide un plan.

    Retourne :
        (plan préparé, meta d'erreur)
    """
    enhanced_plan = enhance_plan(plan)

    if enhanced_plan is None:
        return (
            None,
            invalid_plan_meta(
                "[Planner] Step mal formé "
                "(doit être une liste de dicts)"
            ),
        )

    # === DÉDUPLICATION UNIQUE (PRÉSERVE L'ORDRE) ===
    if "steps" in enhanced_plan and isinstance(enhanced_plan["steps"], list):
        enhanced_plan["steps"] = deduplicate_file_actions(
            enhanced_plan["steps"]
        )
        logger.debug(
            f"🔧 [VALIDATE_PLAN] After deduplication: "
            f"🔧 {len(enhanced_plan['steps'])} steps"
        )

    if validate_steps(enhanced_plan):
        return enhanced_plan, None

    return (
        None,
        invalid_plan_meta(
            "[Planner] Step mal formé "
            "(doit être un dict)"
        ),
    )


__all__ = [
    "invalid_plan_meta",
    "validate_steps",
    "prepare_plan",
    "get_valid_steps",
]
