# benchmarks/simple/scorer/plan.py

"""Scoring de réponse de type plan JSON."""

from __future__ import annotations

from typing import Any

from .parsing import _try_parse_json
from .primitives import _contains_any, _mean
from .result import ScoreResult


def score_plan(
    response_text: str,
    expected: dict[str, Any],
    threshold: float = 0.7,
) -> ScoreResult:
    """
    Score une réponse de type plan JSON.

    Critères :
        1. JSON parsable
        2. Clés présentes (goal, steps)
        3. goal est un string non vide
        4. steps est une liste non vide
        5. len(steps) dans [min_steps, max_steps]
        6. goal contient au moins un mot-clé de goal_keywords
        7. au moins un step contient un mot-clé de step_keywords_any
    """
    details: dict[str, Any] = {}

    parsed = _try_parse_json(response_text)
    details["json_parsable"] = parsed is not None

    if parsed is None:
        return ScoreResult(
            score=0.0,
            passed=False,
            details=details,
            error="JSON not parsable",
        )

    keys = expected.get("keys", [])
    details["keys_present"] = all(k in parsed for k in keys)

    goal = parsed.get("goal", "")
    steps = parsed.get("steps", [])

    details["goal_is_nonempty_string"] = (
        isinstance(goal, str) and len(goal.strip()) > 0
    )
    details["steps_is_nonempty_list"] = (
        isinstance(steps, list) and len(steps) > 0
    )

    min_steps = expected.get("min_steps", 1)
    max_steps = expected.get("max_steps", 10)
    details["steps_count_in_range"] = (
        isinstance(steps, list)
        and min_steps <= len(steps) <= max_steps
    )

    goal_kw = expected.get("goal_keywords", [])
    details["goal_has_keyword"] = _contains_any(goal, goal_kw)

    step_kw = expected.get("step_keywords_any", [])
    steps_text = (
        " ".join(str(s) for s in steps) if isinstance(steps, list) else ""
    )
    details["steps_have_keyword"] = _contains_any(steps_text, step_kw)

    bools = [
        details["json_parsable"],
        details["keys_present"],
        details["goal_is_nonempty_string"],
        details["steps_is_nonempty_list"],
        details["steps_count_in_range"],
        details["goal_has_keyword"],
        details["steps_have_keyword"],
    ]

    score_value = _mean(bools)
    return ScoreResult(
        score=round(score_value, 3),
        passed=score_value >= threshold,
        details=details,
    )
