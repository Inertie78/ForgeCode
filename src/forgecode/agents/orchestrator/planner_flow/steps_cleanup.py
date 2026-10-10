# agents/orchestrator/planner_flow/steps_cleanup.py

"""Nettoyage et normalisation des steps d'un plan."""

from __future__ import annotations

import re
from typing import Any

from forgecode.core.logger import LoggerManager

logger = LoggerManager.get_logger(__name__)


# ---------------------------------------------------------------------------
# CLASSIFICATION DES TOOLS
# ---------------------------------------------------------------------------

# Tools IDEMPOTENTS : même appel répété = même résultat.
# → dédupliquables sans risque.
_READ_TOOLS = {
    "read_file",
    "list_files",
    "search_in_files",
    "file_exists",
    "find_symbol",
    "code_mapper",
    "summarize_project",
    "analyze_dependencies",
    "generate_architecture",
    "git_status",
    "git_diff",
}

# Tools SÉQUENTIELS : l'ordre et les arguments comptent.
# → NE JAMAIS dédupliquer.
#
# Note : `write_file` est volontairement dans cette liste.
# Le planner peut légitimement écrire 2x sur le même fichier
# (création puis mise à jour). Dédupliquer ferait perdre la
# 2ᵉ écriture. Le risque de doublon exact est faible.
_SEQUENTIAL_TOOLS = {
    "write_file",
    "edit_file",
    "append_file",
    "delete_file",
    "apply_patch",
    "generate_patch_from_instructions",
    "generate_diff",
    "ast_edit",
    "create_directory",
    "run_command",
    "run_tests",
    "finish",
    "shell_security",
    "search_web",
    "scrape_url",
    "git_commit",
    "git_revert",
    "process_manager",
}


def _normalize_path(path: str) -> str:
    """Normalise un chemin : retire ./ et / initiaux."""
    normalized = path.strip()
    if normalized.startswith("./"):
        normalized = normalized[2:]
    if normalized.startswith("/"):
        normalized = normalized[1:]
    return normalized


def deduplicate_file_actions(
    steps: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    """
    Élimine les actions de LECTURE redondantes sur le même fichier.

    ⚠️ IMPORTANT : ne déduplique QUE les tools idempotents
    (_READ_TOOLS). Les tools séquentiels (write, edit, run_command,
    generate_patch_from_instructions, …) sont TOUJOURS conservés.

    PRÉSERVE L'ORDRE ORIGINAL des steps.
    """
    if not steps:
        return steps

    seen_read_paths: set[str] = set()
    result: list[dict[str, Any]] = []
    dedup_count = 0

    for step in steps:
        tool = step.get("tool", "")
        path = step.get("path") or step.get("target_file")

        # Tools séquentiels → TOUJOURS conservés (jamais dédupliqués)
        if tool in _SEQUENTIAL_TOOLS:
            result.append(step)
            continue

        # Steps sans fichier → toujours conservés
        if not path or not isinstance(path, str):
            result.append(step)
            continue

        # Tools idempotents avec path → dédup par (tool, path)
        if tool in _READ_TOOLS:
            key = f"{tool}::{_normalize_path(path)}"

            if key not in seen_read_paths:
                seen_read_paths.add(key)
                result.append(step)
            else:
                dedup_count += 1
                logger.debug(
                    "🔧 [VALIDATE_PLAN] Deduplicated idempotent "
                    "action on %s (tool=%s)", path, tool,
                )
            continue

        # Tool inconnu → par prudence, on le CONSERVE
        result.append(step)

    if dedup_count > 0:
        logger.info(
            "🔍 [VALIDATE_PLAN] Deduplicated %d idempotent "
            "action(s), %d → %d steps",
            dedup_count, len(steps), len(result),
        )

    return result


# ---------------------------------------------------------------------------
# NORMALISATION DES TESTS
# ---------------------------------------------------------------------------

def normalize_test_step(step: dict[str, Any]) -> dict[str, Any]:
    """
    Convertit automatiquement run_command pytest en run_tests.

    C'est un filet de sécurité : si le planner utilise run_command
    pour exécuter des tests, on le convertit en run_tests.
    """
    if not isinstance(step, dict):
        return step

    if step.get("tool") != "run_command":
        return step

    command = step.get("command", "")

    if not isinstance(command, str):
        return step

    # Détecter les commandes de test
    test_keywords = ["pytest", "test", "unittest", "nosetests", "py.test"]

    if any(keyword in command.lower() for keyword in test_keywords):
        # ⚠️ Ne PAS convertir `pytest --version` (info, pas exécution)
        if "--version" in command or " -V " in command:
            return step

        logger.info(
            "🔍 [VALIDATE_PLAN] Converting run_command to run_tests: "
            "'%s' → run_tests", command,
        )

        return {
            "type": "execute",
            "tool": "run_tests",
            "path": step.get("path", "."),
            "timeout": step.get("timeout", 60),
            "max_output": step.get("max_output", 8000),
        }

    return step


def normalize_test_steps(
    steps: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    """Applique la normalisation des tests à tous les steps."""
    return [normalize_test_step(step) for step in steps]


# ---------------------------------------------------------------------------
# CORRECTION DES STEPS MAL ROUTÉS (extract_to_file)
# ---------------------------------------------------------------------------

# Mots-clés d'intention d'extraction (FR + EN)
_EXTRACTION_KEYWORDS = (
    "extract", "extrait", "extraire",
    "move to", "move into", "split",
    "refactor", "déplace", "déplacer",
    "décompose", "décomposer",
)

# Patterns pour parser source / target depuis un texte
_TARGET_PATTERN = re.compile(
    r"(?:to|into|vers|dans)\s+([a-zA-Z0-9_./-]+\.py)",
    re.IGNORECASE,
)
_SOURCE_PATTERN = re.compile(
    r"(?:from|de|depuis)\s+([a-zA-Z0-9_./-]+\.py)",
    re.IGNORECASE,
)
_ANY_PY_PATTERN = re.compile(r"([a-zA-Z0-9_./-]+\.py)")

# Cibles standard pour les extractions successives
_DEFAULT_TARGETS = ("models.py", "utils.py", "main.py")


def is_wrong_extract_step(step: dict[str, Any]) -> bool:
    """
    Détecte un step mal routé par le LLM :

    - tool == generate_patch_from_instructions
    - path == None

    Cas typique : le planner veut extraire du code mais choisit
    generate_patch_from_instructions au lieu d'extract_to_file,
    sans savoir quoi mettre dans 'path' → il met None.
    """
    if not isinstance(step, dict):
        return False
    if step.get("tool") != "generate_patch_from_instructions":
        return False
    return step.get("path") is None

def is_wrong_auto_refactor_step(step: dict[str, Any]) -> bool:
    """
    Détecte un step mal routé qui devrait être auto_refactor.

    Cas :
        - tool == generate_patch_from_instructions
        - path défini (un fichier valide)
        - instructions vides, "No instructions provided", ou
          contient un mot-clé de refactoring ("refactor", "clean",
          "reduce complexity", "split")
    """
    if not isinstance(step, dict):
        return False
    if step.get("tool") != "generate_patch_from_instructions":
        return False
    if not step.get("path"):
        return False  # path=None → autre bug (is_wrong_extract_step)

    instructions = step.get("instructions", "")
    if not isinstance(instructions, str):
        return False

    # Cas 1 : instructions vides ou placeholder
    lowered = instructions.lower().strip()
    if not lowered or lowered in (
        "no instructions provided",
        "n/a",
        "none",
    ):
        return True

    # Cas 2 : mot-clé de refactoring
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


def _collect_used_targets(
    all_steps: list[dict[str, Any]],
) -> set[str]:
    """
    Collecte les targets déjà utilisés par des extract_to_file.

    Retourne un set[str] (jamais None).
    """
    used: set[str] = set()
    for s in all_steps:
        if not isinstance(s, dict):
            continue
        if s.get("tool") != "extract_to_file":
            continue
        target = s.get("target")
        if isinstance(target, str) and target:
            used.add(target)
    return used


def _extract_source(text: str) -> str | None:
    """Extrait un fichier source depuis un texte."""
    match = _SOURCE_PATTERN.search(text or "")
    if match:
        return match.group(1)
    match = _ANY_PY_PATTERN.search(text or "")
    return match.group(1) if match else None


def _extract_target(
    text: str,
    excluded: set[str] | None = None,
) -> str | None:
    """
    Extrait un fichier cible depuis un texte.

    Args:
        text: texte à parser
        excluded: ensemble de targets déjà utilisés (skip)
    """
    excluded = excluded or set()
    for match in _TARGET_PATTERN.finditer(text or ""):
        candidate = match.group(1)
        if candidate not in excluded:
            return candidate
    return None


def _guess_target_from_context(
    all_steps: list[dict[str, Any]],
    user_input: str = "",
    excluded_targets: set[str] | None = None,
) -> str | None:
    """
    Devine le target pour une extraction quand il n'est pas
    explicitement mentionné dans les instructions.

    Args:
        all_steps: steps du plan (fallback si excluded_targets absent)
        user_input: demande originale (candidats dans l'ordre d'apparition)
        excluded_targets: targets déjà pris (prioritaire si fourni)
    """
    # Priorité : excluded_targets fourni explicitement
    if excluded_targets is not None:
        used_targets = set(excluded_targets)
    else:
        used_targets = _collect_used_targets(all_steps)

    # 1. Candidats depuis user_input (dans l'ordre d'apparition)
    candidates: list[str] = []
    seen: set[str] = set()
    for match in _ANY_PY_PATTERN.findall(user_input or ""):
        if match not in seen and match not in used_targets:
            seen.add(match)
            candidates.append(match)

    # Retirer la source la plus probable
    source_guess = _extract_source(user_input)
    if source_guess and source_guess in candidates:
        candidates.remove(source_guess)

    if candidates:
        return candidates[0]

    # 2. Fallback standard (skip les utilisés)
    for fallback in _DEFAULT_TARGETS:
        if fallback not in used_targets:
            return fallback

    return None


def fix_wrong_extract_step(
    step: dict[str, Any],
    all_steps: list[dict[str, Any]],
    user_input: str,
    excluded_targets: set[str] | None = None,
) -> dict[str, Any] | None:
    """
    Corrige un step mal routé en extract_to_file.

    Args:
        step: step à corriger
        all_steps: tous les steps (pour deviner target si absent)
        user_input: demande originale (pour deviner source/target)
        excluded_targets: targets déjà pris (si fourni, priorité
                          sur all_steps pour la collecte)

    Retourne le step corrigé, ou None si on ne peut pas deviner
    source/target (dans ce cas, l'appelant doit skip le step).
    """
    instructions = step.get("instructions", "")

    # Priorité : excluded_targets fourni explicitement
    if excluded_targets is not None:
        used_targets = set(excluded_targets)
    else:
        used_targets = _collect_used_targets(all_steps)

    # Source : dans les instructions ou dans user_input
    source = _extract_source(instructions) or _extract_source(user_input)

    # Target : skip ceux déjà utilisés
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


def clean_wrong_extract_steps(
    plan: dict[str, Any],
    user_input: str = "",
) -> dict[str, Any]:
    """
    Corrige les steps mal routés dans un plan.

    Filet de sécurité déterministe : on ne compte pas sur le LLM
    pour router correctement. Si on détecte le pattern "extraction
    mal routée", on corrige automatiquement.

    Règles :
      - Un step est candidat si tool == generate_patch_from_instructions
        ET path is None.
      - On vérifie l'intention d'extraction dans les instructions
        ou dans user_input.
      - Si on peut deviner source/target → on réécrit en extract_to_file.
      - Sinon → on SKIP le step (mieux que crash).

    Implémentation : on itère UNE SEULE FOIS sur les steps.
    Les targets utilisés sont accumulés au fur et à mesure
    (via used_targets) pour garantir que chaque extract_to_file
    reçoive un target distinct.
    """
    if not isinstance(plan, dict):
        return plan

    steps = plan.get("steps")
    if not isinstance(steps, list):
        return plan

    fixed_steps: list[dict[str, Any]] = []
    fix_count = 0
    skip_count = 0

    # Accumulateur de targets déjà pris : init avec les extract
    # présents dans le plan initial, puis enrichi à chaque fix.
    used_targets = _collect_used_targets(steps)

    for step in steps:
        if is_wrong_extract_step(step):
            instr = step.get("instructions", "")
            if has_extraction_intent(instr) or has_extraction_intent(user_input):
                fixed = fix_wrong_extract_step(
                    step=step,
                    all_steps=steps,
                    user_input=user_input,
                    excluded_targets=used_targets,
                )
                if fixed is not None:
                    fixed_steps.append(fixed)
                    fix_count += 1
                    target = fixed.get("target")
                    if isinstance(target, str) and target:
                        used_targets.add(target)
                    continue
                skip_count += 1
                logger.warning(
                    "⚠️ [StepsCleanup] Skipping unfixable step: %s",
                    str(instr)[:80],
                )
                continue

        # NOUVEAU : correction auto_refactor
        if is_wrong_auto_refactor_step(step):
            path = step.get("path", "")
            logger.info(
                "🔧 [StepsCleanup] Fixed: generate_patch_from_instructions → "
                "auto_refactor(path=%s)",
                path,
            )
            fixed_step = {
                "type": "edit",
                "tool": "auto_refactor",
                "path": path,
                "max_rank": "B",
            }
            fixed_steps.append(fixed_step)
            fix_count += 1
            continue

        fixed_steps.append(step)

    if fix_count or skip_count:
        logger.info(
            "🔧 [StepsCleanup] Auto-fix: %d step(s) fixed, "
            "%d step(s) skipped",
            fix_count, skip_count,
        )

    new_plan = dict(plan)
    new_plan["steps"] = fixed_steps
    return new_plan


__all__ = [
    "deduplicate_file_actions",
    "normalize_test_step",
    "normalize_test_steps",
    "clean_wrong_extract_steps",
    "is_wrong_extract_step",
    "fix_wrong_extract_step",
    "has_extraction_intent",
]
