# utils/json/extract.py

from __future__ import annotations

import json
import re
from typing import Any

# ---------------------------------------------------------------------------
# REGEX PRÉ-COMPILÉES (perf + clarté)
# ---------------------------------------------------------------------------

_MARKDOWN_PREFIX_RE = re.compile(r"^```(?:json)?\s*")
_MARKDOWN_SUFFIX_RE = re.compile(r"\s*```$")
_SIMPLE_OBJECT_RE = re.compile(r"\{[^{}]*\}", re.DOTALL)
_NESTED_OBJECT_RE = re.compile(
    r"\{[^{}]*(\{[^{}]*\}[^{}]*)*\}",
    re.DOTALL,
)
_SINGLE_QUOTE_RE = re.compile(r"'([^']*)'")

# ---------------------------------------------------------------------------
# FALLBACK
# ---------------------------------------------------------------------------

_FALLBACK_RESPONSE: dict[str, Any] = {
    "approve": False,
    "issues": ["ReviewerAgent returned invalid JSON."],
}


# ---------------------------------------------------------------------------
# HELPERS BAS NIVEAU
# ---------------------------------------------------------------------------


def _try_parse(text: str) -> dict[str, Any] | None:
    """
    Essaie de parser `text` en JSON.

    Retourne le dict si succès, None sinon.
    Rejette les résultats qui ne sont pas des objets (listes, scalaires).
    """
    try:
        result = json.loads(text)
    except (json.JSONDecodeError, TypeError):
        return None

    if isinstance(result, dict):
        return result

    return None


def _strip_markdown(text: str) -> str:
    """Retire les fences markdown ```json ... ``` d'un texte."""
    cleaned = _MARKDOWN_PREFIX_RE.sub("", text)
    cleaned = _MARKDOWN_SUFFIX_RE.sub("", cleaned)
    return cleaned.strip()


def _extract_first_match(
    pattern: re.Pattern[str],
    text: str,
) -> dict[str, Any] | None:
    """Applique un pattern regex et parse la première correspondance."""
    match = pattern.search(text)
    if not match:
        return None

    return _try_parse(match.group(0).strip())


def _fix_single_quotes(text: str) -> str:
    """Remplace les guillemets simples par des doubles."""
    return _SINGLE_QUOTE_RE.sub(r'"\1"', text)


# ---------------------------------------------------------------------------
# STRATÉGIES D'EXTRACTION (chacune retourne dict | None)
# ---------------------------------------------------------------------------


def _strategy_direct(text: str) -> dict[str, Any] | None:
    """Stratégie 1 : parser directement."""
    return _try_parse(text)


def _strategy_cleaned(text: str) -> dict[str, Any] | None:
    """Stratégie 2 : retirer les fences markdown et parser."""
    cleaned = _strip_markdown(text)
    if not cleaned or cleaned == text:
        return None
    return _try_parse(cleaned)


def _strategy_simple_object(text: str) -> dict[str, Any] | None:
    """Stratégie 3 : chercher un objet JSON simple {…}."""
    return _extract_first_match(_SIMPLE_OBJECT_RE, text)


def _strategy_nested_object(text: str) -> dict[str, Any] | None:
    """Stratégie 4 : chercher un objet JSON imbriqué {…{…}…}."""
    return _extract_first_match(_NESTED_OBJECT_RE, text)


def _strategy_fixed_quotes(text: str) -> dict[str, Any] | None:
    """Stratégie 5 : corriger les guillemets simples puis parser."""
    return _try_parse(_fix_single_quotes(text))


# Ordre d'application
_STRATEGIES = (
    _strategy_direct,
    _strategy_cleaned,
    _strategy_simple_object,
    _strategy_nested_object,
    _strategy_fixed_quotes,
)


# ---------------------------------------------------------------------------
# API PUBLIQUE
# ---------------------------------------------------------------------------


def extract_json(text: Any) -> dict[str, Any]:
    """
    Extrait le premier JSON valide trouvé dans le texte.

    Essaie dans l'ordre :
        1. parse direct
        2. strip markdown ```json ... ```
        3. regex objet simple {…}
        4. regex objet imbriqué {…{…}…}
        5. correction des guillemets simples

    Retourne le premier dict trouvé, ou un fallback
    compatible ReviewerAgent si aucun n'est valide.

    Le fallback est :
        {"approve": False, "issues": ["ReviewerAgent returned invalid JSON."]}
    """
    if not text or not isinstance(text, str):
        return dict(_FALLBACK_RESPONSE)

    stripped = text.strip()
    if not stripped:
        return dict(_FALLBACK_RESPONSE)

    for strategy in _STRATEGIES:
        result = strategy(stripped)
        if result is not None:
            return result

    return dict(_FALLBACK_RESPONSE)
