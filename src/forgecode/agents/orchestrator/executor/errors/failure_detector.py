# agents/orchestrator/executor/errors/failure_detector.py

"""
 Détection d'échec de test.

 Le statut explicite est prioritaire sur ToolResult.success,
 car pytest retourne le code 5 lorsqu'aucun test n'est collecté.
+
+Bug B (NO_TESTS) : un run_tests qui ne collecte aucun test est
+traité comme un échec de vérification (pas un succès silencieux).
+Le contrat de run_tests est "les tests passent → succès, sinon échec".
 """

from __future__ import annotations

from typing import Any

from forgecode.tools.base_tool import ToolResult

from ..constants import (
    STATUS_FAIL,
    STATUS_NO_TESTS,
    STATUS_PASS,
)


# ---------------------------------------------------------------------------
# PUBLIC API
# ---------------------------------------------------------------------------

def did_test_fail(result: Any) -> bool:
    """
    Détermine si un résultat de TEST indique un échec fonctionnel.

    États reconnus :
        - PASS      → False
        - NO_TESTS  → True (échec de vérification, pas de succès silencieux)
        - FAIL      → True

    Args:
        result: Résultat à analyser

    Returns:
        True si tests échoués, False sinon
    """
    if result is None:
        return False

    if isinstance(result, ToolResult):
        return _check_tool_result(result)

    if isinstance(result, dict):
        return _check_dict(result)

    if isinstance(result, str):
        return _check_string(result)

    return _check_generic(result)


# ---------------------------------------------------------------------------
# HELPERS - TOOL RESULT
# ---------------------------------------------------------------------------

def _check_tool_result(result: ToolResult) -> bool:
    """Vérifie un ToolResult."""
    metadata = result.metadata or {}
    status = _normalize_status(metadata.get("status"))

    explicit = _status_to_result(status)

    if explicit is not None:
        return explicit

    output = result.output

    if isinstance(output, dict):
        summary_result = _check_summary(output.get("summary"))

        if summary_result is not None:
            return summary_result

    return result.success is False


# ---------------------------------------------------------------------------
# HELPERS - DICT
# ---------------------------------------------------------------------------

def _check_dict(result: dict[str, Any]) -> bool:
    """Vérifie un dict."""
    # 1. Statut explicite (prioritaire)
    explicit = _status_to_result(
        _normalize_status(result.get("status"))
    )

    if explicit is not None:
        return explicit

    # 2. Statut dans metadata
    metadata_result = _check_dict_metadata(result)

    if metadata_result is not None:
        return metadata_result

    # 3. Statut dans output.summary
    summary_result = _check_dict_summary(result)

    if summary_result is not None:
        return summary_result

    # 4. Fallback : success
    return result.get("success") is False


def _check_dict_metadata(
    result: dict[str, Any],
) -> bool | None:
    """
    Vérifie le statut dans result["metadata"].

    Returns:
        True / False / None (pas de statut explicite)
    """
    metadata = result.get("metadata")

    if not isinstance(metadata, dict):
        return None

    status = _normalize_status(metadata.get("status"))

    return _status_to_result(status)


def _check_dict_summary(
    result: dict[str, Any],
) -> bool | None:
    """
    Vérifie le statut dans result["output"]["summary"].

    Returns:
        True / False / None (pas de summary)
    """
    output = result.get("output")

    if not isinstance(output, dict):
        return None

    return _check_summary(output.get("summary"))


# ---------------------------------------------------------------------------
# HELPERS - STRING
# ---------------------------------------------------------------------------

def _check_string(result: str) -> bool:
    """Vérifie une string."""
    normalized = result.strip().lower()

    if not normalized:
        return False

    if "no tests ran" in normalized:
        return False

    if normalized in _FAILURE_STRINGS:
        return True

    return normalized.startswith(_FAILURE_PREFIXES)


_FAILURE_STRINGS: frozenset[str] = frozenset({
    "failed",
    "failure",
    "error",
    "tests failed",
})

_FAILURE_PREFIXES: tuple[str, ...] = (
    "failed:",
    "failure:",
    "error:",
)


# ---------------------------------------------------------------------------
# HELPERS - GENERIC
# ---------------------------------------------------------------------------

def _check_generic(result: Any) -> bool:
    """Vérifie un objet générique."""
    status = _normalize_status(getattr(result, "status", ""))

    explicit = _status_to_result(status)

    if explicit is not None:
        return explicit

    success = getattr(result, "success", None)

    return success is False


# ---------------------------------------------------------------------------
# HELPERS - SUMMARY
# ---------------------------------------------------------------------------

def _check_summary(
    summary: Any,
) -> bool | None:
    """
    Vérifie un summary.

    Returns:
        True / False / None (inconnu)
    """
    if not isinstance(summary, dict):
        return None

    # 1. Statut explicite
    explicit = _status_to_result(
        _normalize_status(summary.get("status"))
    )

    if explicit is not None:
        return explicit

    # 2. Zéro test collecté
    tests = summary.get("tests")

    if isinstance(tests, int) and tests == 0:
        return True

    # 3. Échecs ou erreurs positifs
    if _has_positive_count(summary, "failed"):
        return True

    if _has_positive_count(summary, "errors"):
        return True

    return None


def _has_positive_count(
    summary: dict[str, Any],
    key: str,
) -> bool:
    """Vérifie qu'un compteur du summary est > 0."""
    value = summary.get(key, 0)

    return isinstance(value, int) and value > 0


# ---------------------------------------------------------------------------
# HELPERS - STATUS
# ---------------------------------------------------------------------------

def _status_to_result(status: str) -> bool | None:
    """
    Convertit un statut normalisé en résultat.

    Returns:
        False pour PASS
        True pour FAIL / NO_TESTS (NO_TESTS = échec de vérification)
        None pour statut inconnu
    """
    if status == STATUS_NO_TESTS:
        return True

    if status == STATUS_PASS:
        return False

    if status == STATUS_FAIL:
        return True

    return None


def _normalize_status(status: Any) -> str:
    """Normalise un statut en majuscules."""
    return str(status).strip().upper()
