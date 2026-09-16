# agents/orchestrator/handlers/analysis/step_validator.py

"""
Validation du step d'analyse.

Responsabilité unique : vérifier que le step est bien formé
et qu'il correspond au type attendu.
"""

from __future__ import annotations

from typing import Any

from .constants import (
    CONTENT_KEY,
    EXPECTED_STEP_TYPE,
)
from .errors import (
    ERROR_STEP_NOT_DICT,
    ERROR_WRONG_STEP_TYPE,
)


# ---------------------------------------------------------------------------
# PUBLIC API
# ---------------------------------------------------------------------------

def validate_analysis_step(
    step: Any,
) -> dict[str, Any]:
    """
    Valide un step d'analyse.

    Args:
        step: Step brut à valider

    Returns:
        Le step validé (avec content en str)

    Raises:
        ValueError: Si le step est invalide
    """
    _check_is_dict(step)
    _check_step_type(step)

    return _normalize_step(step)


def extract_content(
    step: dict[str, Any],
) -> str:
    """
    Extrait le contenu textuel du step.

    Args:
        step: Step validé

    Returns:
        Contenu sous forme de str (jamais None)
    """
    content = step.get(CONTENT_KEY, "")

    if not isinstance(content, str):
        content = str(content)

    return content


# ---------------------------------------------------------------------------
# HELPERS
# ---------------------------------------------------------------------------

def _check_is_dict(step: Any) -> None:
    """Vérifie que le step est un dict."""
    if not isinstance(step, dict):
        raise ValueError(ERROR_STEP_NOT_DICT)


def _check_step_type(
    step: dict[str, Any],
) -> None:
    """Vérifie que le type est 'analysis'."""
    step_type = str(
        step.get("type", "")
    ).strip().lower()

    if step_type != EXPECTED_STEP_TYPE:
        raise ValueError(
            ERROR_WRONG_STEP_TYPE.format(
                step_type=step_type,
            )
        )


def _normalize_step(
    step: dict[str, Any],
) -> dict[str, Any]:
    """Normalise le step (content en str)."""
    content = step.get(CONTENT_KEY, "")

    if not isinstance(content, str):
        step[CONTENT_KEY] = str(content)

    return step
