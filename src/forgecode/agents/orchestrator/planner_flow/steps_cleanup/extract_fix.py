# agents/orchestrator/planner_flow/steps_cleanup/extract_fix.py

"""Correction des steps mal routés (extract / auto_refactor)."""

from __future__ import annotations

from typing import Any, Optional

from forgecode.core.logger import LoggerManager

from .extraction import (
    _collect_used_targets,
    _extract_source,
    _extract_target,
    _guess_target_from_context,
    _infer_targets_from_text,
)

logger = LoggerManager.get_logger(__name__)


# Mots-clés d'intention d'extraction (FR + EN)
_EXTRACTION_KEYWORDS = (
    "extract", "extrait", "extraire",
    "move to", "move into", "split",
    "refactor", "déplace", "déplacer",
    "décompose", "décomposer",
)


def is_wrong_extract_step(step: dict[str, Any]) -> bool:
    """
    Détecte un step mal routé :
        - tool == generate_patch_from_instructions
        - path == None
    """
    if not isinstance(step, dict):
        return False
    if step.get("tool") != "generate_patch_from_instructions":
        return False
    return step.get("path") is None


def is_wrong_auto_refactor_step(step: dict[str, Any]) -> bool:
    """
    Détecte un step qui devrait être auto_refactor.

    Cas :
        - tool == generate_patch_from_instructions
        - path défini
        - instructions vides ou contient un mot-clé de refactoring
    """
    if not isinstance(step, dict):
        return False
    if step.get("tool") != "generate_patch_from_instructions":
        return False
    if not step.get("path"):
        return False

    instructions = step.get("instructions", "")
    if not isinstance(instructions, str):
        return False

    lowered = instructions.lower().strip()
    if not lowered or lowered in (
        "no instructions provided",
        "n/a",
        "none",
    ):
        return True

    refactor_keywords = (
        "refactor", "clean up", "reduce complexity",
        "improve quality", "split function",
    )
    return any(kw in lowered for kw in refactor_keywords)


def has_extraction_intent(text: Any) -> bool:
    """Détecte une intention d'extraction dans un texte."""
    if not isinstance(text, str):
        return False
    lower = text.lower()
    return any(kw in lower for kw in _EXTRACTION_KEYWORDS)


def fix_wrong_extract_step(
    step: dict[str, Any],
    all_steps: list[dict[str, Any]],
    user_input: str,
    excluded_targets: Optional[set[str]] = None,
) -> Optional[dict[str, Any]]:
    """
    Corrige un step mal routé en extract_to_file.

    Retourne le step corrigé, ou None si on ne peut pas deviner
    source/target.

    #32-bis — Distingue cascade et extraction multiple :
        Les cibles connues (déjà utilisées par des steps
        `extract_to_file`) ET les cibles inférées du `user_input`
        (patterns "into X.py, Y.py, Z.py" / "vers" / "dans") sont
        exclues des candidats source. Une source est un .py qui
        n'apparaît PAS comme cible dans le plan.

    Args:
        step: le step à corriger.
        all_steps: tous les steps du plan (pour le contexte).
        user_input: la demande originale de l'utilisateur.
        excluded_targets: targets déjà consommés (optionnel).

    Returns:
        Le step corrigé, ou None.
    """
    instructions = step.get("instructions", "")

    if excluded_targets is not None:
        used_targets = set(excluded_targets)
    else:
        used_targets = _collect_used_targets(all_steps)

    # #32-bis : inférer les cibles depuis le user_input pour ne pas
    # les confondre avec des sources.
    inferred_targets = _infer_targets_from_text(user_input)
    source_excluded = used_targets | inferred_targets

    source = (
        _extract_source(instructions, excluded_targets=source_excluded)
        or _extract_source(user_input, excluded_targets=source_excluded)
    )

    target = (
        _extract_target(instructions, excluded=used_targets)
        or _extract_target(user_input, excluded=used_targets)
        or _guess_target_from_context(
            all_steps,
            user_input,
            excluded_targets=used_targets,
        )
    )

    if not source or not target:
        logger.warning(
            "⚠️ [StepsCleanup] Cannot auto-fix step "
            "(missing source or target): %s",
            instructions[:80],
        )
        return None

    logger.info(
        "🔧 [StepsCleanup] Fixed: generate_patch_from_instructions → "
        "extract_to_file(source=%s, target=%s)",
        source, target,
    )

    fixed = dict(step)
    fixed["tool"] = "extract_to_file"
    fixed["source"] = source
    fixed["target"] = target
    fixed.pop("path", None)
    fixed.pop("new_content", None)
    return fixed


# ---------------------------------------------------------------------------
# HELPERS DE clean_wrong_extract_steps
# ---------------------------------------------------------------------------


def _try_fix_extract_step(
    step: dict[str, Any],
    steps: list[dict[str, Any]],
    user_input: str,
    used_targets: set[str],
) -> tuple[Optional[dict[str, Any]], bool]:
    """
    Tente de corriger un step mal routé extract.

    Returns:
        (fixed_step_or_None, was_handled)
        - was_handled=True si le step a été traité (fix OU skip)
        - was_handled=False si ce n'était pas un step à fixer
    """
    if not is_wrong_extract_step(step):
        return None, False

    instr = step.get("instructions", "")
    if not (
        has_extraction_intent(instr)
        or has_extraction_intent(user_input)
    ):
        return None, False

    fixed = fix_wrong_extract_step(
        step=step,
        all_steps=steps,
        user_input=user_input,
        excluded_targets=used_targets,
    )
    return fixed, True


def _make_auto_refactor_step(path: str) -> dict[str, Any]:
    """Construit le dict step de remplacement pour auto_refactor."""
    return {
        "type": "edit",
        "tool": "auto_refactor",
        "path": path,
        "max_rank": "B",
    }


# ---------------------------------------------------------------------------
# API
# ---------------------------------------------------------------------------


def _process_steps(
    steps: list[dict[str, Any]],
    user_input: str,
    used_targets: set[str],
) -> tuple[list[dict[str, Any]], int, int]:
    """
    Parcourt les steps et corrige ceux qui sont mal routés.

    Returns:
        (fixed_steps, fix_count, skip_count)
    """
    fixed_steps: list[dict[str, Any]] = []
    fix_count = 0
    skip_count = 0

    for step in steps:
        fixed, handled = _try_fix_extract_step(
            step, steps, user_input, used_targets,
        )
        if handled:
            if fixed is not None:
                fixed_steps.append(fixed)
                fix_count += 1
                target = fixed.get("target")
                if isinstance(target, str) and target:
                    used_targets.add(target)
            else:
                skip_count += 1
                logger.warning(
                    "⚠️ [StepsCleanup] Skipping unfixable step: %s",
                    str(step.get("instructions", ""))[:80],
                )
            continue

        if is_wrong_auto_refactor_step(step):
            path = step.get("path", "")
            logger.info(
                "🔧 [StepsCleanup] Fixed: "
                "generate_patch_from_instructions → "
                "auto_refactor(path=%s)",
                path,
            )
            fixed_steps.append(_make_auto_refactor_step(path))
            fix_count += 1
            continue

        fixed_steps.append(step)

    return fixed_steps, fix_count, skip_count


def clean_wrong_extract_steps(
    plan: dict[str, Any],
    user_input: str = "",
) -> dict[str, Any]:
    """
    Corrige les steps mal routés dans un plan.

    Filet de sécurité déterministe.

    Règles :
      - Un step est candidat si tool == generate_patch_from_instructions
        ET path is None.
      - On vérifie l'intention d'extraction.
      - Si on peut deviner source/target → réécrit en extract_to_file.
      - Sinon → SKIP.
      - is_wrong_auto_refactor_step → réécrit en auto_refactor.
    """
    if not isinstance(plan, dict):
        return plan

    steps = plan.get("steps")
    if not isinstance(steps, list):
        return plan

    used_targets = _collect_used_targets(steps)
    fixed_steps, fix_count, skip_count = _process_steps(
        steps, user_input, used_targets,
    )

    if fix_count or skip_count:
        logger.info(
            "🔧 [StepsCleanup] Auto-fix: %d step(s) fixed, "
            "%d step(s) skipped",
            fix_count, skip_count,
        )

    new_plan = dict(plan)
    new_plan["steps"] = fixed_steps
    return new_plan
