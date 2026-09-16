# agents/specialized/planner/plan_validator.py

"""
Validation globale d'un plan.

Responsabilité unique : valider et normaliser un plan
complet avant son exécution.

Découpage :
    - validate_plan     : point d'entrée
    - _validate_step    : route un step vers le bon validator
    - _build_fallback   : construit un plan de fallback si vide
"""

from __future__ import annotations

from typing import Any

from .constants import (
    STEP_TYPE_ANALYSIS,
    STEP_TYPE_AST_EDIT,
    STEP_TYPE_EDIT,
    STEP_TYPE_EXECUTE,
    STEP_TYPE_FINISH,
    STEP_TYPE_LIST,
    STEP_TYPE_READ,
    STEP_TYPE_REVIEW,
    STEP_TYPE_SEARCH,
    STEP_TYPE_TEST,
)
from .validators.analysis import validate_analysis
from .validators.ast_edit import validate_ast_edit
from .validators.control import validate_control_step
from .validators.edit import validate_edit
from .validators.execute import validate_execute
from .validators.list import validate_list
from .validators.read import validate_read
from .validators.search import validate_search


# ---------------------------------------------------------------------------
# PUBLIC API
# ---------------------------------------------------------------------------

def validate_plan(
    plan: dict[str, Any],
    allowed_paths: list[str],
    logger: Any,
) -> dict[str, Any]:
    """
    Valide et corrige le plan pour garantir un format exécutable.

    Args:
        plan: Plan brut à valider
        allowed_paths: Liste des chemins autorisés
        logger: Logger pour debug

    Returns:
        Plan validé
    """
    logger.debug("🔧 [VALIDATE_PLAN] Incoming plan: %s", plan)
    logger.debug("🔧 [VALIDATE_PLAN] Allowed paths: %s", allowed_paths)

    plan.setdefault("goal", "Undefined goal")

    steps = _extract_steps(plan)
    validated = _validate_all_steps(steps, allowed_paths, logger)

    if not validated:
        validated = _build_fallback(plan, allowed_paths, logger)

    logger.debug("🔧 [VALIDATE_PLAN] Final validated steps: %s", validated)
    plan["steps"] = validated

    return plan


# ---------------------------------------------------------------------------
# HELPERS - STEPS EXTRACTION
# ---------------------------------------------------------------------------

def _extract_steps(
    plan: dict[str, Any],
) -> list[Any]:
    """Extrait les steps du plan (liste vide si invalide)."""
    steps = plan.get("steps") or []

    if not isinstance(steps, list):
        return []

    return steps


# ---------------------------------------------------------------------------
# HELPERS - STEP VALIDATION
# ---------------------------------------------------------------------------

def _validate_all_steps(
    steps: list[Any],
    allowed_paths: list[str],
    logger: Any,
) -> list[dict[str, Any]]:
    """Valide tous les steps et retourne ceux qui sont valides."""
    validated: list[dict[str, Any]] = []

    for step in steps:
        if not isinstance(step, dict):
            logger.debug("🔧 [VALIDATE_PLAN] Step ignored (not a dict)")
            continue

        validated_step = validate_step(step, allowed_paths, logger)

        if validated_step:    # 👈 Filtre les dicts vides
            validated.append(validated_step)

    return validated


def validate_step(
    step: dict[str, Any],
    allowed_paths: list[str],
    logger: Any,
) -> dict[str, Any]:    # 👈 Plus de | None
    """
    Valide et normalise un step individuel.

    Args:
        step: Step à valider
        allowed_paths: Liste des chemins autorisés
        logger: Logger pour debug

    Returns:
        Step normalisé ou dict vide si invalide
    """
    step_type = step.get("type")

    if not isinstance(step_type, str):
        logger.debug("🔧 [VALIDATE_PLAN] Invalid step type: %r", step_type)
        return {}

    validators = _build_validator_registry(allowed_paths, logger)
    validator = validators.get(step_type)

    if validator is None:
        logger.debug("🔧 [VALIDATE_PLAN] Unknown step ignored: %s", step)
        return {}

    return validator(step)


def _build_validator_registry(
    allowed_paths: list[str],
    logger: Any,
) -> dict[str, Any]:
    """
    Construit le registre des validators.

    Returns:
        Dict {step_type: callable}
    """
    return {
        STEP_TYPE_ANALYSIS: validate_analysis,
        STEP_TYPE_AST_EDIT: lambda step: validate_ast_edit(
            step,
            allowed_paths,
            logger,
        ),
        STEP_TYPE_EDIT: lambda step: validate_edit(
            step,
            allowed_paths,
            logger,
        ),
        STEP_TYPE_READ: lambda step: validate_read(
            step,
            allowed_paths,
            logger,
        ),
        STEP_TYPE_SEARCH: lambda step: validate_search(
            step,
            allowed_paths,
            logger,
        ),
        STEP_TYPE_LIST: lambda step: validate_list(
            step,
            allowed_paths,
            logger,
        ),
        STEP_TYPE_REVIEW: validate_control_step,
        STEP_TYPE_TEST: validate_control_step,
        STEP_TYPE_FINISH: validate_control_step,
        STEP_TYPE_EXECUTE: validate_execute,
    }


# ---------------------------------------------------------------------------
# HELPERS - FALLBACK
# ---------------------------------------------------------------------------

def _build_fallback(
    plan: dict[str, Any],
    allowed_paths: list[str],
    logger: Any,
) -> list[dict[str, Any]]:
    """
    Construit un plan de fallback si aucun step n'est valide.

    Args:
        plan: Plan original
        allowed_paths: Liste des chemins autorisés
        logger: Logger

    Returns:
        Liste de steps de fallback
    """
    logger.warning(
        "⚠️ [VALIDATE_PLAN] No valid steps found, adding fallback"
    )

    goal = plan.get("goal", "Tâche")
    steps: list[dict[str, Any]] = []

    # 1. Analyse
    steps.append({
        "type": STEP_TYPE_ANALYSIS,
        "content": f"Plan généré pour : {goal}",
    })

    # 2. Édition (selon les chemins autorisés)
    steps.append(_build_fallback_edit(goal, allowed_paths))

    # 3. Review
    steps.append({"type": STEP_TYPE_REVIEW})

    # 4. Test
    steps.append({"type": STEP_TYPE_TEST})

    # 5. Finish
    steps.append({"type": STEP_TYPE_FINISH})

    return steps


def _build_fallback_edit(
    goal: str,
    allowed_paths: list[str],
) -> dict[str, Any]:
    """Construit le step d'édition du fallback."""
    if allowed_paths:
        return {
            "type": STEP_TYPE_EDIT,
            "tool": "generate_patch_from_instructions",
            "path": allowed_paths[0],
            "instructions": goal,
        }

    return {
        "type": STEP_TYPE_EDIT,
        "tool": "write_file",
        "path": "new_file.py",
        "new_content": "# Code à créer",
    }
