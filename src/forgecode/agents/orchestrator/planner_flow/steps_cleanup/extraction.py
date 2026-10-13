# agents/orchestrator/planner_flow/steps_cleanup/extraction.py

"""Extraction de source / target depuis un texte ou un contexte."""

from __future__ import annotations

import re
from typing import Any, Optional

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

# #32-bis — énumérations de cibles après into/vers/dans.
# Supporte les séparateurs : virgule, "and", "et", "puis", espaces.
_INTO_LIST_PATTERN = re.compile(
    r"(?:into|vers|dans)\s+"
    r"((?:[a-zA-Z0-9_./-]+\.py"
    r"(?:\s*(?:,|and|et|puis|\s)\s*[a-zA-Z0-9_./-]+\.py)*))",
    re.IGNORECASE,
)

# Cibles standard pour les extractions successives
_DEFAULT_TARGETS = ("models.py", "utils.py", "main.py")

def _collect_used_targets(
    all_steps: list[dict[str, Any]],
) -> set[str]:
    """Collecte les targets déjà utilisés par des extract_to_file."""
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


# ---------------------------------------------------------------------------
# INFÉRENCE DES TARGETS DEPUIS LE TEXTE (#32-bis)
# ---------------------------------------------------------------------------


def _infer_targets_from_text(text: str) -> set[str]:
    """
    Infère les cibles probables depuis un texte.

    Détecte :
        - les énumérations après "into" / "vers" / "dans",
          avec séparateurs virgule / and / et / puis / espaces :
          "Split shapes.py into base.py, shapes_impl.py, factory.py"
          → {base.py, shapes_impl.py, factory.py}
          "Refactor shapes.py into base.py and factory.py"
          → {base.py, factory.py}
        - les mentions unitaires "to X.py" / "into X.py" / etc.

    Note : ne détecte PAS les cibles quand elles sont citées AVANT
    la source dans la phrase (cas linguistiquement ambigu).

    Args:
        text: texte à analyser.

    Returns:
        Ensemble des .py mentionnés comme cibles probables.
    """
    targets: set[str] = set()
    if not isinstance(text, str):
        return targets

    # 1. Énumérations après into/vers/dans
    for match in _INTO_LIST_PATTERN.finditer(text):
        for py in _ANY_PY_PATTERN.findall(match.group(1)):
            targets.add(py)

    # 2. Mentions unitaires "to/into/vers/dans X.py"
    for match in _TARGET_PATTERN.finditer(text):
        targets.add(match.group(1))

    return targets

def _extract_source(
    text: str,
    excluded_targets: Optional[set[str]] = None,
) -> Optional[str]:
    """
    Extrait un fichier source depuis un texte.

    Ordre de recherche :
        1. Pattern explicite "from/de/depuis X.py"
        2. Premier .py qui n'est PAS dans `excluded_targets`

    #32-bis : `excluded_targets` permet d'ignorer les cibles
    connues (steps existants + cibles inférées du user_input)
    pour ne pas les confondre avec des sources.

    Args:
        text: texte à analyser.
        excluded_targets: fichiers à exclure des candidats.

    Returns:
        Le nom du fichier source, ou None.
    """
    match = _SOURCE_PATTERN.search(text or "")
    if match:
        return match.group(1)

    # Fallback : premier .py qui n'est PAS une cible connue
    excluded = excluded_targets or set()
    for candidate in _ANY_PY_PATTERN.findall(text or ""):
        if candidate not in excluded:
            return candidate

    return None


def _extract_target(
    text: str,
    excluded: Optional[set[str]] = None,
) -> Optional[str]:
    """Extrait un fichier cible depuis un texte."""
    excluded = excluded or set()
    for match in _TARGET_PATTERN.finditer(text or ""):
        candidate = match.group(1)
        if candidate not in excluded:
            return candidate
    return None


# ---------------------------------------------------------------------------
# HELPERS DE _guess_target_from_context
# ---------------------------------------------------------------------------


def _collect_candidates(
    user_input: str,
    used_targets: set[str],
) -> list[str]:
    """
    Candidats depuis user_input (ordre d'apparition, dédupliqués,
    sans le source probable).
    """
    candidates: list[str] = []
    seen: set[str] = set()
    for match in _ANY_PY_PATTERN.findall(user_input or ""):
        if match not in seen and match not in used_targets:
            seen.add(match)
            candidates.append(match)

    source_guess = _extract_source(user_input)
    if source_guess and source_guess in candidates:
        candidates.remove(source_guess)

    return candidates


def _fallback_target(used_targets: set[str]) -> Optional[str]:
    """Premier target de _DEFAULT_TARGETS non utilisé."""
    for fallback in _DEFAULT_TARGETS:
        if fallback not in used_targets:
            return fallback
    return None


# ---------------------------------------------------------------------------
# API
# ---------------------------------------------------------------------------


def _guess_target_from_context(
    all_steps: list[dict[str, Any]],
    user_input: str = "",
    excluded_targets: Optional[set[str]] = None,
) -> Optional[str]:
    """
    Devine le target pour une extraction quand il n'est pas
    explicitement mentionné dans les instructions.
    """
    if excluded_targets is not None:
        used_targets = set(excluded_targets)
    else:
        used_targets = _collect_used_targets(all_steps)

    candidates = _collect_candidates(user_input, used_targets)
    if candidates:
        return candidates[0]

    return _fallback_target(used_targets)
