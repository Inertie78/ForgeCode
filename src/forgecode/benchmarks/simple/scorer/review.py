# benchmarks/simple/scorer/review.py

"""Scoring de réponse de type review JSON."""

from __future__ import annotations

from typing import Any

from .parsing import _try_parse_json
from .primitives import _contains_any, _mean
from .result import ScoreResult


def score_review(
    response_text: str,
    expected: dict[str, Any],
    threshold: float = 0.7,
) -> ScoreResult:
    """
    Score une réponse de type review JSON.

    Critères :
        1. JSON parsable
        2. Clés présentes (bug_found, explanation)
        3. bug_found == expected["bug_found"]
        4. explanation contient un mot-clé de explanation_keywords_any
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

    expected_bug = bool(expected.get("bug_found", True))
    actual_bug_raw = parsed.get("bug_found")
    actual_bug = actual_bug_raw if isinstance(actual_bug_raw, bool) else None

    details["bug_found_matches"] = actual_bug == expected_bug
    details["actual_bug_found"] = actual_bug

    explanation = parsed.get("explanation", "")
    kw = expected.get("explanation_keywords_any", [])
    details["explanation_has_keyword"] = _contains_any(explanation, kw)

    bools = [
        details["json_parsable"],
        details["keys_present"],
        details["bug_found_matches"],
        details["explanation_has_keyword"],
    ]

    score_value = _mean(bools)
    return ScoreResult(
        score=round(score_value, 3),
        passed=score_value >= threshold,
        details=details,
    )
