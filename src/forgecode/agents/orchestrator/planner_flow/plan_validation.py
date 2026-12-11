# agents/orchestrator/planner_flow/plan_validation.py

"""Validation structurelle d'un plan."""

from __future__ import annotations

from typing import Any

from forgecode.core.logger import LoggerManager

from .ast_enhancement import enhance_plan, get_valid_steps
from .steps_cleanup import (
    clean_wrong_extract_steps,
    deduplicate_file_actions,
)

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
    user_input: str = "",
) -> tuple[dict[str, Any] | None, dict[str, Any] | None]:
    """Prépare et valide un plan pour l'exécution.

    D34.4-01 : valide que chaque step est exécutable APRÈS
    l'enrichissement AST (qui ajoute ``type``/``tool`` aux steps
    AST).

    Args:
        plan: le plan brut du planner
        user_input: la demande originale

    Retourne :
        (plan préparé, meta d'erreur)
    """
    # 1. Corriger les steps mal routés AVANT tout autre traitement
    plan = clean_wrong_extract_steps(plan, user_input=user_input)

    # 2. Enrichissement AST (ajoute type/tool aux steps AST)
    enhanced_plan = enhance_plan(plan)

    if enhanced_plan is None:
        return (
            None,
            invalid_plan_meta(
                "[Planner] Step mal formé "
                "(doit être une liste de dicts)"
            ),
        )

    # 3. D34.4-01 : valider l'exécutabilité APRÈS enrichissement
    error = _check_steps_executable(enhanced_plan)
    if error is not None:
        return None, invalid_plan_meta(error)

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

# Types connus du dispatcher (cf. step_dispatcher/constants.py
# HANDLER_NAMES + les deux hardcodés "ast_edit" et "edit").
# NOTE : "write_file", "run_tests", "read_file" sont des TOOLS,
# pas des types — ils sont routés via "edit" ou "test".
_KNOWN_STEP_TYPES: frozenset[str] = frozenset({
    "analysis",
    "edit",
    "read",
    "search",
    "list",
    "ast_edit",
    "test",
    "review",
    "command",
    "execute",  # alias historique de "command"
    "finish",
})

def _check_steps_executable(plan: dict[str, Any]) -> str | None:
    """Vérifie que tous les steps sont exécutables (D34.4-01).

    Un step est exécutable si au moins un champ parmi :

    - ``type`` (schéma ReAct / AutonomousPlanner) : le dispatcher
      déduit le tool du type (``ast_edit`` → ``ast_edit`` tool).
    - ``tool`` (schéma ReAct direct).
    - ``path`` (schéma ReAct partiel, hint pour enhance/dispatcher).
    - ``instructions`` (schéma ReAct, agent coding).

    Returns:
        ``None`` si tous les steps sont exécutables, sinon un
        message d'erreur précis.
    """
    for step in plan.get("steps") or []:
        if not isinstance(step, dict):
            continue
        error = _check_one_step_executable(step)
        if error is not None:
            return error
    return None

def _check_one_step_executable(step: dict[str, Any]) -> str | None:
    """Vérifie qu'un step est exécutable. Retourne ``None`` si OK."""
    if _step_has_executable_field(step):
        return None
    step_id = step.get("id", "?")
    return (
        f"[Planner] Step {step_id} has no executable field "
        f"(type, tool, path, or instructions). "
        f"Got: type={step.get('type')!r}, tool={step.get('tool')!r}, "
        f"path={step.get('path')!r}."
    )

def _step_has_executable_field(step: dict[str, Any]) -> bool:
    """Retourne ``True`` si le step a au moins un champ exécutable."""
    raw_type = step.get("type")
    step_type = (
        raw_type.strip().lower()
        if isinstance(raw_type, str) and raw_type.strip()
        else None
    )
    if step_type in _KNOWN_STEP_TYPES:
        return True
    if step.get("tool"):
        return True
    if step.get("path"):
        return True
    if step.get("instructions") or step.get("instruction"):
        return True
    return False

__all__ = [
    "invalid_plan_meta",
    "validate_steps",
    "prepare_plan",
    "get_valid_steps",
]
