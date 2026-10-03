# agents/specialized/planner/extraction/plan_extractor.py

"""
Extraction du plan depuis la réponse du LLM.

Responsabilité unique : extraire et valider la structure
JSON du plan généré par le LLM.

Découpage :
    - extract_plan          : point d'entrée
    - _clean_text           : nettoie le markdown
    - _try_extract_json     : tentative principale
    - _try_regex_extract    : tentative regex
    - _empty_plan           : plan vide
"""

from __future__ import annotations

import json
import re
from typing import Any

from forgecode.utils.json.extract import extract_json

from .intelligent_fallback import build_intelligent_fallback
from ..reordering import reorder_steps


# ---------------------------------------------------------------------------
# CONSTANTS
# ---------------------------------------------------------------------------

JSON_BLOCK_START: str = r"```json\s*"
JSON_BLOCK_END: str = r"```\s*"

JSON_REGEX_PATTERN: str = r"\{[^{}]*(\{[^{}]*\}[^{}]*)*\}"

FILE_PATTERN: str = r"[\w/]+\.py"

DEFAULT_FILE_PATH: str = "hello.py"


# ---------------------------------------------------------------------------
# PUBLIC API
# ---------------------------------------------------------------------------

def extract_plan(
    text: str | None,
    goal: str,
    logger: Any,
) -> dict[str, Any]:
    """
    Extrait et valide la structure JSON du LLM.

    Ordre de tentative :
        1. Nettoyage + extract_json
        2. Regex
        3. Fallback intelligent

    Args:
        text: Réponse brute du LLM
        goal: Objectif utilisateur
        logger: Logger pour debug

    Returns:
        Plan extrait (toujours valide)
    """
    if not text or not isinstance(text, str):
        logger.error("🚨 [PLANNER] Invalid text for extraction")
        return _empty_plan(goal)

    # 1. Nettoyage
    cleaned = _clean_text(text)

    # 2. Tentative principale
    plan = _try_extract_json(cleaned)

    if plan is not None:
        return plan

    # 3. Tentative regex
    plan = _try_regex_extract(cleaned)

    if plan is not None:
        return plan

    # 4. Fallback intelligent
    logger.warning(
        "⚠️ [PLANNER] No valid JSON found, creating fallback plan"
    )

    return build_intelligent_fallback(cleaned, goal)


# ---------------------------------------------------------------------------
# HELPERS - CLEANING
# ---------------------------------------------------------------------------

def _clean_text(text: str) -> str:
    """Nettoie le texte (retire le markdown)."""
    text = re.sub(JSON_BLOCK_START, "", text)
    text = re.sub(JSON_BLOCK_END, "", text)

    return text.strip()


# ---------------------------------------------------------------------------
# HELPERS - EXTRACT JSON
# ---------------------------------------------------------------------------

def _try_extract_json(
    text: str,
) -> dict[str, Any] | None:
    """
    Tente d'extraire un plan via extract_json.

    Returns:
        Plan validé ou None
    """
    try:
        plan = extract_json(text)
    except Exception:
        return None

    if not isinstance(plan, dict):
        return None

    steps = plan.get("steps")

    if not steps:
        return None

    plan["steps"] = reorder_steps(steps)

    return plan


# ---------------------------------------------------------------------------
# HELPERS - REGEX EXTRACT
# ---------------------------------------------------------------------------

def _try_regex_extract(
    text: str,
) -> dict[str, Any] | None:
    """
    Tente d'extraire un plan via regex.

    Returns:
        Plan validé ou None
    """
    matches = re.findall(JSON_REGEX_PATTERN, text, re.DOTALL)

    for match in matches:
        plan = _parse_json_match(match)

        if plan is not None:
            return plan

    return None


def _parse_json_match(
    match: Any,
) -> dict[str, Any] | None:
    """
    Parse un match regex en plan.

    Returns:
        Plan validé ou None
    """
    # Regex retourne parfois des tuples
    if isinstance(match, tuple):
        match = match[0]

    match = match.strip()

    if not (match.startswith("{") and match.endswith("}")):
        return None

    try:
        plan = json.loads(match)
    except Exception:
        return None

    if not isinstance(plan, dict):
        return None

    steps = plan.get("steps")

    if not steps:
        return None

    plan["steps"] = reorder_steps(steps)

    return plan


# ---------------------------------------------------------------------------
# HELPERS - EMPTY PLAN
# ---------------------------------------------------------------------------

def _empty_plan(goal: str) -> dict[str, Any]:
    """Construit un plan vide de fallback."""
    return {
        "goal": goal,
        "steps": [],
    }
