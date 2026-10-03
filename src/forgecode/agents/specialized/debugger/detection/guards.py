# agents/specialized/debugger/detection/guards.py

from __future__ import annotations

import json
from typing import Any

from forgecode.core.logger import LoggerManager

from ..constants import INVALID_AST_ERROR

logger = LoggerManager.get_logger(__name__)


def _check_reviewer_verdict(
    verdict: Any,
) -> str | None:
    """
    Vérifie si le verdict du reviewer rejette.
    Retourne un message de log si bloquant, None sinon.
    """
    if not isinstance(verdict, dict):
        return None

    if verdict.get("approve") is False:
        return "Review rejected - not auto-approving"

    if verdict.get("verdict") == "reject":
        return "Review rejected (verdict) - not auto-approving"

    return None


def _check_error_type(metadata: dict[str, Any]) -> str | None:
    """Vérifie le champ error_type du metadata."""
    if metadata.get("error_type") == INVALID_AST_ERROR:
        return "AST error - not auto-approving"
    return None


def _check_last_error(metadata: dict[str, Any]) -> str | None:
    """Vérifie le champ last_error du metadata."""
    last_error = metadata.get("last_error", "")
    if not isinstance(last_error, str):
        return None

    if "AST" in last_error or INVALID_AST_ERROR in last_error.lower():
        return "AST error in last_error - not auto-approving"

    return None


def _check_last_result_dict(parsed: dict[str, Any]) -> str | None:
    """Vérifie un last_result parsé en dict."""
    if parsed.get("error_type") == INVALID_AST_ERROR:
        return "AST error in last_result - not auto-approving"

    error = parsed.get("error")
    if error and "AST" in str(error):
        return "AST error in last_result - not auto-approving"

    if parsed.get("approve") is False:
        return "Review rejection in last_result - not auto-approving"

    return None


def _parse_last_result(last_result: Any) -> dict[str, Any] | None:
    """Parse last_result en dict. None si échec."""
    if not isinstance(last_result, str):
        return None

    try:
        parsed = json.loads(last_result)
    except (json.JSONDecodeError, TypeError, ValueError):
        return None

    if isinstance(parsed, dict):
        return parsed

    return None


def _check_last_result(last_result: Any) -> str | None:
    """Vérifie le champ last_result."""
    parsed = _parse_last_result(last_result)
    if parsed is None:
        return None

    return _check_last_result_dict(parsed)


def check_blocking_signals(
    ctx: Any,
) -> bool:
    """
    Retourne True si un signal bloquant empêche l'auto-approbation
    (review rejetée, erreur AST, etc.).
    """
    metadata = getattr(ctx, "metadata", {})
    last_result = getattr(ctx, "last_result", "")

    if isinstance(metadata, dict):
        # Verdict du reviewer
        msg = _check_reviewer_verdict(metadata.get("reviewer_verdict", {}))
        if msg:
            logger.debug("🔧 [DEBUGGER] %s", msg)
            return True

        # Erreur AST
        msg = _check_error_type(metadata)
        if msg:
            logger.debug("🔧 [DEBUGGER] %s", msg)
            return True

        # last_error
        msg = _check_last_error(metadata)
        if msg:
            logger.debug("🔧 [DEBUGGER] %s", msg)
            return True

    # last_result
    msg = _check_last_result(last_result)
    if msg:
        logger.debug("🔧 [DEBUGGER] %s", msg)
        return True

    return False
