# agents/orchestrator/planner_flow/steps_cleanup/extract_fix.py

"""Correction des steps mal routés (extract / auto_refactor / write_file).

Ce module corrige les steps générés par le planner qui utilisent
le mauvais outil, AVANT exécution (pas après échec).

Règles appliquées dans l'ordre :

    1. ``generate_patch_from_instructions`` avec ``path=None``
       ET intention d'extraction dans les instructions/user_input
       → ``extract_to_file`` (si source/target devinables)

    2. ``generate_patch_from_instructions`` avec instructions vides
       ou de refactoring
       → ``auto_refactor``

    3. ``generate_patch_from_instructions`` avec ``path`` non nul
       (fichier existant)
       → ``write_file`` (fix principal : coding_qwen32b renvoie
         systématiquement des fragments avec generate_patch)

    4. Tout autre step → inchangé

Le pipeline aval (``generate_patch_from_instructions.tool_pkg``)
conserve ses 3 tentatives (standard → renforcée → full-file) et son
``is_fragment`` comme filet de sécurité, mais en pratique la règle 3
empêche ce chemin d'être emprunté sur des fichiers existants.
"""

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


# ---------------------------------------------------------------------------
# CONSTANTES
# ---------------------------------------------------------------------------

# Mots-clés d'intention d'extraction (FR + EN)
_EXTRACTION_KEYWORDS: tuple[str, ...] = (
    "extract", "extrait", "extraire",
    "move to", "move into", "split",
    "refactor", "déplace", "déplacer",
    "décompose", "décomposer",
)

# Mots-clés d'intention de refactoring (pour auto_refactor)
_REFACTOR_KEYWORDS: tuple[str, ...] = (
    "refactor", "clean up", "reduce complexity",
    "improve quality", "split function",
)

# Instructions "vides" à considérer comme absentes
_EMPTY_INSTRUCTIONS: frozenset[str] = frozenset({
    "no instructions provided",
    "n/a",
    "none",
})


# ---------------------------------------------------------------------------
# DÉTECTION DES STEPS MAL ROUTÉS
# ---------------------------------------------------------------------------


def is_wrong_extract_step(step: dict[str, Any]) -> bool:
    """Détecte un step mal routé vers ``extract_to_file``.

    Un step est considéré mal routé s'il utilise
    ``generate_patch_from_instructions`` avec ``path=None`` : dans ce
    cas, le planner a probablement voulu extraire du code vers un
    nouveau fichier, pas patcher un fichier inexistant.

    Args:
        step: Step du plan (dict).

    Returns:
        True si le step est un ``generate_patch_from_instructions``
        avec ``path=None`` (devrait être ``extract_to_file``).
    """
    if not isinstance(step, dict):
        return False
    if step.get("tool") != "generate_patch_from_instructions":
        return False
    return step.get("path") is None


def is_wrong_auto_refactor_step(step: dict[str, Any]) -> bool:
    """Détecte un step qui devrait être ``auto_refactor``.

    Un step est considéré mal routé s'il utilise
    ``generate_patch_from_instructions`` avec un ``path`` valide mais
    des instructions vides ou purement de refactoring (nettoyage,
    réduction de complexité…). Dans ce cas, ``auto_refactor`` est plus
    adapté (il utilise xenon/pylint pour cibler les fonctions trop
    complexes).

    Args:
        step: Step du plan.

    Returns:
        True si le step doit être converti en ``auto_refactor``.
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
    if not lowered or lowered in _EMPTY_INSTRUCTIONS:
        return True

    return any(kw in lowered for kw in _REFACTOR_KEYWORDS)


def has_extraction_intent(text: Any) -> bool:
    """Détecte une intention d'extraction dans un texte libre.

    Args:
        text: Texte à analyser (instructions, user_input…).

    Returns:
        True si le texte contient un mot-clé d'extraction
        (``extract``, ``split``, ``move to``…).
    """
    if not isinstance(text, str):
        return False
    lower = text.lower()
    return any(kw in lower for kw in _EXTRACTION_KEYWORDS)


def is_generate_patch_on_existing_file(step: dict[str, Any]) -> bool:
    """Détecte un ``generate_patch_from_instructions`` sur fichier existant.

    Condition : ``tool == generate_patch_from_instructions`` ET
    ``path`` non nul ET non vide.

    Le ``read_injection`` du planner injecte un ``read_file`` avant
    chaque ``edit``, donc ``path`` pointe vers un fichier qui existe
    déjà dans le workspace. On considère que **tout**
    ``generate_patch`` sur un fichier existant doit être converti en
    ``write_file`` : c'est le seul outil fiable avec
    ``coding_qwen32b`` (qui renvoie systématiquement des fragments
    avec ``generate_patch``).

    Args:
        step: Step du plan.

    Returns:
        True si le step doit être converti en ``write_file``.
    """
    if not isinstance(step, dict):
        return False
    if step.get("tool") != "generate_patch_from_instructions":
        return False
    # path None → déjà géré par is_wrong_extract_step
    # path vide → laissé au tool (erreur claire)
    return bool(step.get("path"))


# ---------------------------------------------------------------------------
# FIX EXTRACT
# ---------------------------------------------------------------------------


def fix_wrong_extract_step(
    step: dict[str, Any],
    all_steps: list[dict[str, Any]],
    user_input: str,
    excluded_targets: Optional[set[str]] = None,
) -> Optional[dict[str, Any]]:
    """Corrige un step mal routé en ``extract_to_file``.

    Devine ``source`` et ``target`` à partir des instructions et/ou
    du ``user_input``, en excluant les cibles déjà consommées par
    d'autres steps du plan.

    Args:
        step: Step à corriger.
        all_steps: Tous les steps du plan (pour le contexte).
        user_input: Demande originale de l'utilisateur.
        excluded_targets: Cibles déjà consommées (optionnel).

    Returns:
        Le step corrigé (dict), ou None si ``source``/``target``
        ne peuvent pas être devinés de façon fiable.
    """
    instructions = step.get("instructions", "")

    if excluded_targets is not None:
        used_targets = set(excluded_targets)
    else:
        used_targets = _collect_used_targets(all_steps)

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
# FIX WRITE_FILE (fix principal)
# ---------------------------------------------------------------------------


def fix_generate_patch_to_write_file(
    step: dict[str, Any],
    user_input: str,
) -> Optional[dict[str, Any]]:
    """Transforme ``generate_patch_from_instructions`` en ``write_file``.

    Utilisé quand le planner a généré un ``generate_patch`` sur un
    fichier existant. Le LLM ``coding_qwen32b`` ne respecte pas le
    contrat "renvoie un diff" : il renvoie un fragment de code. Avec
    ``write_file``, il renvoie le fichier complet, ce qui est le
    comportement attendu.

    Le ``new_content`` est laissé vide : il sera rempli par le
    pipeline d'exécution (write_file génère le contenu complet via
    son propre appel LLM).

    Args:
        step: Step original (``generate_patch_from_instructions``).
        user_input: Demande originale de l'utilisateur (conservée
            dans le step pour le contexte du LLM).

    Returns:
        Le step corrigé (``write_file`` avec ``path`` + ``new_content``
        vide), ou None si ``path`` est absent.
    """
    path = step.get("path")
    if not path:
        return None

    instructions = step.get("instructions", "")

    logger.info(
        "🔧 [StepsCleanup] Fixed: generate_patch_from_instructions → "
        "write_file(path=%s)",
        path,
    )

    return {
        "type": "edit",
        "tool": "write_file",
        "path": path,
        # Le new_content sera rempli par write_file (appel LLM dédié).
        "new_content": "",
        "instructions": instructions,
        "fallback_reason": "generate_patch_on_existing_file",
    }


# ---------------------------------------------------------------------------
# HELPERS INTERNES
# ---------------------------------------------------------------------------


def _try_fix_extract_step(
    step: dict[str, Any],
    steps: list[dict[str, Any]],
    user_input: str,
    used_targets: set[str],
) -> tuple[Optional[dict[str, Any]], bool]:
    """Tente de corriger un step mal routé vers ``extract_to_file``.

    Args:
        step: Step à examiner.
        steps: Tous les steps du plan (contexte).
        user_input: Demande originale.
        used_targets: Cibles déjà consommées.

    Returns:
        Tuple ``(fixed_step_or_None, was_handled)`` :
        - ``was_handled=False`` : le step n'est pas concerné.
        - ``was_handled=True, fixed=None`` : concerné mais pas fixable.
        - ``was_handled=True, fixed=dict`` : corrigé.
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
    """Construit le dict step de remplacement pour ``auto_refactor``.

    Args:
        path: Chemin du fichier à refactorer.

    Returns:
        Step ``auto_refactor`` avec ``max_rank=B``.
    """
    return {
        "type": "edit",
        "tool": "auto_refactor",
        "path": path,
        "max_rank": "B",
    }


def _process_steps(
    steps: list[dict[str, Any]],
    user_input: str,
    used_targets: set[str],
) -> tuple[list[dict[str, Any]], int, int]:
    """Parcourt les steps et corrige ceux qui sont mal routés.

    Règles appliquées dans l'ordre (première qui matche gagne) :
        1. ``extract_to_file`` (si ``path=None`` + intention)
        2. ``auto_refactor`` (si instructions vides/refactoring)
        3. ``write_file`` (si ``generate_patch`` sur fichier existant)
        4. inchangé

    Args:
        steps: Steps du plan.
        user_input: Demande originale.
        used_targets: Cibles déjà consommées.

    Returns:
        Tuple ``(fixed_steps, fix_count, skip_count)``.
    """
    fixed_steps: list[dict[str, Any]] = []
    fix_count = 0
    skip_count = 0

    for step in steps:
        # 1. Fix extract (path=None + intention d'extraction)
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

        # 2. Fix auto_refactor (instructions vides/refactoring)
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

        # 3. Fix write_file — DÉSACTIVÉ
        # ⚠️ La conversion generate_patch → write_file avec
        # new_content="" crée des fichiers vides. Le vrai fix est
        # dans le prompt du planner (user_prompt_builder.py) qui
        # force write_file avec contenu complet.
        # if is_generate_patch_on_existing_file(step):
        #     fallback = fix_generate_patch_to_write_file(step, user_input)
        #     if fallback is not None:
        #         fixed_steps.append(fallback)
        #         fix_count += 1
        #         continue

        # 4. Step inchangé
        fixed_steps.append(step)

    return fixed_steps, fix_count, skip_count


# ---------------------------------------------------------------------------
# API PUBLIQUE
# ---------------------------------------------------------------------------


def clean_wrong_extract_steps(
    plan: dict[str, Any],
    user_input: str = "",
) -> dict[str, Any]:
    """Corrige les steps mal routés dans un plan (filet de sécurité).

    Applique ``_process_steps`` sur les steps du plan et retourne un
    nouveau plan (le plan original n'est pas muté).

    Args:
        plan: Plan généré par le planner (dict avec clé ``steps``).
        user_input: Demande originale de l'utilisateur.

    Returns:
        Le plan corrigé (copie), ou ``plan`` inchangé si mal formé.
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


__all__ = [
    "clean_wrong_extract_steps",
    "fix_generate_patch_to_write_file",
    "fix_wrong_extract_step",
    "has_extraction_intent",
    "is_generate_patch_on_existing_file",
    "is_wrong_auto_refactor_step",
    "is_wrong_extract_step",
]
