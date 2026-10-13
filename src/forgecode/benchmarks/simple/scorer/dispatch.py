# benchmarks/simple/scorer/dispatch.py

"""Dispatch vers le bon scorer selon task['scoring']."""

from __future__ import annotations

from typing import Any, Callable

from .code import score_code
from .plan import score_plan
from .result import ScoreResult
from .review import score_review


_SCORERS: dict[str, Callable[..., ScoreResult]] = {
    "plan": score_plan,
    "code": score_code,
    "review": score_review,
}


def score(
    response_text: str,
    task: dict[str, Any],
    threshold: float = 0.7,
) -> ScoreResult:
    """
    Dispatch vers le bon scorer selon task["scoring"].

    Lève ValueError si :
        - le champ 'scoring' est absent
        - le champ 'scoring' n'est pas un string non vide
        - le scoring est inconnu
    """
    scoring_raw = task.get("scoring")

    if not isinstance(scoring_raw, str) or not scoring_raw:
        raise ValueError(
            f"Task is missing a valid 'scoring' field "
            f"(got {scoring_raw!r}). "
            f"Expected one of: {sorted(_SCORERS)}"
        )

    scoring: str = scoring_raw
    fn = _SCORERS.get(scoring)

    if fn is None:
        raise ValueError(
            f"Unknown scoring type: {scoring!r}. "
            f"Expected one of: {sorted(_SCORERS)}"
        )

    expected = task.get("expected", {})
    return fn(response_text, expected, threshold=threshold)
