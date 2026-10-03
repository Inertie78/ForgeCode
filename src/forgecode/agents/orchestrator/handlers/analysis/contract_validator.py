# agents/orchestrator/handlers/analysis/contract_validator.py

"""
Validation du contrat de retour de l'AnalysisAgent.

Responsabilité unique : vérifier que le retour respecte
strictement le contrat {'analysis': str}.
"""

from __future__ import annotations

from typing import Any

from .constants import (
    ANALYSIS_KEY,
    FORBIDDEN_RESULT_KEYS,
)
from .errors import (
    ERROR_AGENT_RETURNED_PLAN,
    ERROR_INVALID_CONTRACT,
    ERROR_INVALID_RESULT,
    ERROR_NON_STRING_ANALYSIS,
)


# ---------------------------------------------------------------------------
# PUBLIC API
# ---------------------------------------------------------------------------

def validate_analysis_result(result: Any) -> dict[str, Any]:
    """
    Valide le résultat de l'AnalysisAgent.

    Contrat attendu :
        {'analysis': '...'}

    Args:
        result: Résultat brut de l'agent

    Returns:
        Le résultat validé

    Raises:
        RuntimeError: Si le contrat n'est pas respecté
    """
    _check_is_dict(result)
    _check_no_plan_keys(result)
    _check_exact_contract(result)
    _check_string_analysis(result)

    return result


# ---------------------------------------------------------------------------
# CHECKS
# ---------------------------------------------------------------------------

def _check_is_dict(result: Any) -> None:
    """Vérifie que le résultat est un dict."""
    if not isinstance(result, dict):
        raise RuntimeError(ERROR_INVALID_RESULT)


def _check_no_plan_keys(
    result: dict[str, Any],
) -> None:
    """Vérifie qu'aucune clé de plan n'est présente."""
    for key in FORBIDDEN_RESULT_KEYS:
        if key in result:
            raise RuntimeError(ERROR_AGENT_RETURNED_PLAN)


def _check_exact_contract(
    result: dict[str, Any],
) -> None:
    """Vérifie que le contrat est exactement {'analysis': ...}."""
    if set(result.keys()) != {ANALYSIS_KEY}:
        raise RuntimeError(ERROR_INVALID_CONTRACT)


def _check_string_analysis(
    result: dict[str, Any],
) -> None:
    """Vérifie que 'analysis' est une str."""
    if not isinstance(result.get(ANALYSIS_KEY), str):
        raise RuntimeError(ERROR_NON_STRING_ANALYSIS)
