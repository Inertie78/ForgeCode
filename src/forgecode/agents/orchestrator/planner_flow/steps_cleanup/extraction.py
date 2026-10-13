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


def _extract_source(text: str) -> Optional[str]:
    """Extrait un fichier source depuis un texte."""
    match = _SOURCE_PATTERN.search(text or "")
    if match:
        return match.group(1)
    match = _ANY_PY_PATTERN.search(text or "")
    return match.group(1) if match else None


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
