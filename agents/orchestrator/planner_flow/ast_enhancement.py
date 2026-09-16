# agents/orchestrator/planner_flow/ast_enhancement.py

"""Enhancement AST des steps d'un plan."""

from __future__ import annotations

from typing import Any

from .ast_detection import build_ast_step_from_edit
from .constants import AST_OPERATIONS
from .steps_cleanup import normalize_test_steps


def requires_ast_edit(step: dict[str, Any]) -> bool:
    """
    Détermine si un step doit être converti en ast_edit.

    Le planner utilise principalement le champ ``instructions``.
    On accepte également ``instruction`` pour rester compatible
    avec d'anciens plans.
    """
    instruction = (
        step.get("instructions")
        or step.get("instruction")
        or ""
    )

    if not isinstance(instruction, str):
        instruction = str(instruction)

    instruction = instruction.lower()

    return any(
        operation in instruction
        for operation in AST_OPERATIONS
    )


def _build_ast_step(step: dict[str, Any]) -> dict[str, Any]:
    """
    Construit un step AST à partir d'un step planner.

    Les informations déjà présentes dans le step sont conservées
    autant que possible afin d'éviter de perdre les données du planner.
    """
    return {
        "type": "ast_edit",
        "tool": "ast_edit",
        "path": step.get("path"),
        "language": step.get("language", "python"),
        "operation": step.get("operation", "rename_symbol"),
        "target": step.get("target", {}),
        "code": step.get("code"),
        "instructions": (
            step.get("instructions")
            or step.get("instruction")
        ),
    }


def enhance_step(step: dict[str, Any]) -> dict[str, Any]:
    """
    Ajoute la couche AST si le step contient une opération
    nécessitant une modification structurelle du code.

    Si le step est de type "edit" avec des instructions contenant
    "rename", "delete", etc., on le convertit en ast_edit avec
    la bonne opération.

    Les steps déjà de type ast_edit ne sont jamais reconvertis.
    """
    if not isinstance(step, dict):
        return step

    if step.get("type") == "ast_edit":
        return step

    instruction = (
        step.get("instructions")
        or step.get("instruction")
        or ""
    )

    if isinstance(instruction, str) and requires_ast_edit(step):
        return build_ast_step_from_edit(step)

    return step


def enhance_steps(
    steps: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    """
    Transforme les steps nécessitant une opération AST.

    🆕 Applique également la normalisation des tests (run_command → run_tests).
    """
    # Étape 1 : enhancement AST
    enhanced = [enhance_step(step) for step in steps]

    # Étape 2 : normalisation des tests
    normalized = normalize_test_steps(enhanced)

    return normalized


def enhance_plan(
    plan: dict[str, Any],
) -> dict[str, Any] | None:
    """
    Applique l'AST enhancement au plan.

    Le plan doit contenir une liste de dictionnaires dans ``steps``.
    """
    if not isinstance(plan, dict):
        return None

    steps = get_valid_steps(plan)

    if steps is None:
        return None

    plan["steps"] = enhance_steps(steps)

    return plan


def get_valid_steps(
    plan: dict[str, Any],
) -> list[dict[str, Any]] | None:
    """Retourne les steps si leur structure est valide, sinon None."""
    steps = plan.get("steps") or []

    if not isinstance(steps, list):
        return None

    if not all(isinstance(step, dict) for step in steps):
        return None

    return steps


__all__ = [
    "requires_ast_edit",
    "enhance_step",
    "enhance_steps",
    "enhance_plan",
    "get_valid_steps",
]
