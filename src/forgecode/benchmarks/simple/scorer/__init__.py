# benchmarks/simple/scorer/__init__.py

"""
Scorer objectif pour les tâches de benchmark.

Package découpé en sous-modules :
    - result     : ScoreResult
    - primitives : _mean, _contains_any
    - parsing    : _try_parse_json, _extract_function
    - plan       : score_plan
    - code       : score_code, _check_behavior
    - review     : score_review
    - dispatch   : score

L'API publique reste identique à l'ancien module scorer.py.
Les privés _mean, _contains_any, _try_parse_json sont réexportés
pour compat test_scorer.py (imports de privés).
"""

from __future__ import annotations

from .code import score_code
from .dispatch import score
from .parsing import _try_parse_json
from .plan import score_plan
from .primitives import _contains_any, _mean
from .result import ScoreResult
from .review import score_review

__all__ = [
    "ScoreResult",
    "score",
    "score_plan",
    "score_code",
    "score_review",
    # Réexports pour compat test_scorer.py (imports de privés)
    "_contains_any",
    "_mean",
    "_try_parse_json",
]
