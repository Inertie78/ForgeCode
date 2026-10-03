# models/backends/ollama/text_cleaner.py

from __future__ import annotations

import json
import re
from typing import Optional


_MARKDOWN_JSON_PREFIX = "```json"
_MARKDOWN_PREFIX = "```"
_MARKDOWN_SUFFIX = "```"

_JSON_OBJECT_PATTERN = re.compile(
    r"\{[^{}]*(\{[^{}]*\}[^{}]*)*\}",
    re.DOTALL,
)

_GOAL_STEPS_PATTERN = re.compile(
    r'\{[^{}]*"goal"[^{}]*"steps"[^{}]*\}',
    re.DOTALL,
)


def _strip_markdown_fences(text: str) -> str:
    """Retire les ```json / ``` en début et fin de texte."""
    text = text.strip()

    if text.startswith(_MARKDOWN_JSON_PREFIX):
        text = text[len(_MARKDOWN_JSON_PREFIX):]
    elif text.startswith(_MARKDOWN_PREFIX):
        text = text[len(_MARKDOWN_PREFIX):]

    if text.endswith(_MARKDOWN_SUFFIX):
        text = text[: -len(_MARKDOWN_SUFFIX)]

    return text.strip()


def _try_parse_json(candidate: str) -> Optional[str]:
    """Retourne le candidat s'il est un JSON valide, sinon None."""
    try:
        json.loads(candidate)
        return candidate
    except (json.JSONDecodeError, TypeError):
        return None


def _try_extract_first_json_object(text: str) -> Optional[str]:
    """Cherche le premier objet JSON équilibré dans le texte."""
    match = _JSON_OBJECT_PATTERN.search(text)
    if not match:
        return None
    return _try_parse_json(match.group(0).strip())


def _try_extract_goal_steps_json(text: str) -> Optional[str]:
    """Cherche un JSON contenant 'goal' et 'steps'."""
    match = _GOAL_STEPS_PATTERN.search(text)
    if not match:
        return None
    return _try_parse_json(match.group(0).strip())


def clean_text(text: Optional[str]) -> str:
    """
    Nettoie le texte extrait d'une réponse LLM pour isoler un JSON.

    Accepte `None` (les réponses LLM peuvent être vides ou malformées).

    Ordre des tentatives :
        1. Retirer les fences markdown
        2. Le texte entier est-il un JSON valide ?
        3. Chercher un objet JSON équilibré
        4. Chercher un JSON avec "goal" et "steps"
        5. Retourner le texte nettoyé en dernier recours
    """
    if not text or not isinstance(text, str):
        return ""

    cleaned = _strip_markdown_fences(text)

    whole = _try_parse_json(cleaned)
    if whole is not None:
        return whole

    extracted = _try_extract_first_json_object(cleaned)
    if extracted is not None:
        return extracted

    goal_steps = _try_extract_goal_steps_json(cleaned)
    if goal_steps is not None:
        return goal_steps

    return cleaned
