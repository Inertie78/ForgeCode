# agents/specialized/planner/reordering/step_reorderer.py

"""
Réorganisation des steps du plan.

Responsabilité unique : réorganiser les steps selon un ordre
d'exécution logique.

Ordre cible :
    1. Lecture/Découverte (read, list, search)
    2. Analyse initiale
    3. Actions d'édition
    4. Autres actions
    5. Tests
    6. Analyses de vérification
    7. Reviews
    8. Finish

Découpage :
    - reorder_steps       : point d'entrée
    - _categorize_steps   : catégorise les steps
    - _build_ordered_list : assemble selon l'ordre
    - _should_add_review  : décide si review est nécessaire
"""

from __future__ import annotations

from typing import Any

from ..constants import (
    EDIT_TOOLS,
    VALIDATION_KEYWORDS,
)


# ---------------------------------------------------------------------------
# PUBLIC API
# ---------------------------------------------------------------------------

def reorder_steps(
    steps: list[dict[str, Any]] | None,
) -> list[dict[str, Any]]:
    """
    Réorganise les steps pour un ordre d'exécution logique.

    Générique : fonctionne pour n'importe quel plan.

    Args:
        steps: Liste des steps (peut être None)

    Returns:
        Liste réordonnée
    """
    if not steps:
        return []

    categories = _categorize_steps(steps)

    return _build_ordered_list(categories, steps)


# ---------------------------------------------------------------------------
# HELPERS - CATEGORIZATION
# ---------------------------------------------------------------------------

def _categorize_steps(
    steps: list[dict[str, Any]],
) -> dict[str, list[dict[str, Any]]]:
    """
    Catégorise les steps par type.

    Args:
        steps: Liste des steps

    Returns:
        Dict {category: list of steps}
    """
    categories: dict[str, list[dict[str, Any]]] = {
        "analysis_initial": [],
        "analysis_validation": [],
        "edit": [],
        "review": [],
        "test": [],
        "finish": [],
        "read": [],
        "search": [],
        "list": [],
        "other": [],
    }

    for step in steps:
        _categorize_single_step(step, categories)

    return categories


def _categorize_single_step(
    step: dict[str, Any],
    categories: dict[str, list[dict[str, Any]]],
) -> None:
    """
    Catégorise un step individuel.

    Args:
        step: Step à catégoriser
        categories: Dict à remplir
    """
    step_type = step.get("type", "")
    tool = step.get("tool", "")

    if step_type == "finish":
        categories["finish"].append(step)
    elif step_type == "review":
        categories["review"].append(step)
    elif step_type == "test":
        categories["test"].append(step)
    elif step_type == "analysis":
        _categorize_analysis(step, categories)
    elif step_type in ("edit", "ast_edit"):
        categories["edit"].append(step)
    elif step_type == "read":
        categories["read"].append(step)
    elif step_type == "search":
        categories["search"].append(step)
    elif step_type == "list":
        categories["list"].append(step)
    elif tool in EDIT_TOOLS:
        categories["edit"].append(step)
    else:
        categories["other"].append(step)


def _categorize_analysis(
    step: dict[str, Any],
    categories: dict[str, list[dict[str, Any]]],
) -> None:
    """
    Catégorise un step d'analyse (initiale vs validation).

    Une analyse est "validation" si son contenu contient
    des mots-clés de validation (test, review, check, etc.).
    """
    content = step.get("content", "").lower()

    if _is_validation_analysis(content):
        categories["analysis_validation"].append(step)
    else:
        categories["analysis_initial"].append(step)


def _is_validation_analysis(content: str) -> bool:
    """Détermine si une analyse est de type validation."""
    return any(kw in content for kw in VALIDATION_KEYWORDS)


# ---------------------------------------------------------------------------
# HELPERS - ORDERED LIST
# ---------------------------------------------------------------------------

def _build_ordered_list(
    categories: dict[str, list[dict[str, Any]]],
    original_steps: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    """
    Assemble la liste finale dans l'ordre cible.

    Args:
        categories: Steps catégorisés
        original_steps: Steps originaux (pour détecter les edits)

    Returns:
        Liste ordonnée
    """
    result: list[dict[str, Any]] = []

    # 1. Lecture/Découverte
    result.extend(categories["read"])
    result.extend(categories["list"])
    result.extend(categories["search"])

    # 2. Analyse initiale
    result.extend(categories["analysis_initial"])

    # 3. Actions d'édition
    result.extend(categories["edit"])

    # 4. Autres actions
    result.extend(categories["other"])

    # 5. Tests
    result.extend(categories["test"])

    # 6. Analyses de vérification
    result.extend(categories["analysis_validation"])

    # 7. Reviews (uniquement si des édits existent)
    if _should_add_review(original_steps):
        result.extend(categories["review"])

    # 8. Finish (toujours à la fin)
    result.extend(_ensure_finish(categories["finish"]))

    return result


# ---------------------------------------------------------------------------
# HELPERS - REVIEW
# ---------------------------------------------------------------------------

def _should_add_review(
    steps: list[dict[str, Any]],
) -> bool:
    """
    Détermine si on doit ajouter les steps de review.

    Une review n'est ajoutée que si au moins un step d'édition
    est présent dans le plan.
    """
    for step in steps:
        step_type = step.get("type")

        if step_type in ("edit", "ast_edit"):
            return True

    return False


# ---------------------------------------------------------------------------
# HELPERS - FINISH
# ---------------------------------------------------------------------------

def _ensure_finish(
    finish_steps: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    """
    S'assure qu'un step finish est présent.

    Si aucun finish n'est présent, en ajoute un.
    """
    if finish_steps:
        return finish_steps

    return [{"type": "finish"}]
