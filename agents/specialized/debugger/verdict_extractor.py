# agents/specialized/debugger/verdict_extractor.py

from __future__ import annotations

import json
from typing import Any

from forgecode.core.logger import LoggerManager

logger = LoggerManager.get_logger(__name__)


def _try_parse_json(text: Any) -> dict[str, Any] | None:
    """Tente de parser un texte en dict JSON. Retourne None si échec."""
    if not isinstance(text, str) or not text:
        return None

    try:
        parsed = json.loads(text)
    except (TypeError, ValueError, json.JSONDecodeError):
        return None

    if isinstance(parsed, dict):
        return parsed

    return None


def _verdict_from_parsed(parsed: dict[str, Any]) -> dict[str, Any] | None:
    """
    Construit un verdict à partir d'un dict de résultat d'exécution
    en échec. Retourne None si le résultat n'est pas une erreur.
    """
    has_error = parsed.get("success") is False or parsed.get("error")

    if not has_error:
        return None

    return {
        "type": "execution_error",
        "valid": False,
        "fix_required": True,
        "error": parsed.get("error", "Execution error"),
        "error_type": parsed.get("error_type"),
    }


def extract_verdict_from_last_result(
    last_result: Any,
) -> dict[str, Any] | None:
    """
    Extrait un verdict synthétique depuis last_result
    quand aucun verdict du reviewer n'est disponible.

    Retourne None si last_result n'est pas exploitable ou n'est pas
    un échec.
    """
    parsed = _try_parse_json(last_result)
    if parsed is None:
        return None

    return _verdict_from_parsed(parsed)
