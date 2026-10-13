# benchmarks/agentic/scorer/__init__.py

"""
Scorer du benchmark agentique.

Package découpé en sous-modules :
    - constants   : poids, seuils, regex
    - types       : WorkflowStep, WorkflowScore, TypedDicts
    - quality     : QualityMetrics
    - criteria    : critères de scoring multi-critères
    - diagnostics : errors, false_positives, reviewer, agents
    - workflow    : score_workflow

L'API publique reste identique à l'ancien module scorer.py.
_score_external_tests est réexporté pour compat test.
"""

from __future__ import annotations

from .constants import (
    DEFAULT_THRESHOLD,
    FALLBACK_NO_EXTERNAL_TESTS_MAX,
    QUALITY_REGRESSION_THRESHOLD,
    STEP_CODER,
    STEP_DEBUGGER,
    WEIGHT_EXTERNAL_TESTS,
    WEIGHT_EXTERNAL_TESTS_Q,
    WEIGHT_NAMING,
    WEIGHT_NAMING_Q,
    WEIGHT_QUALITY,
    WEIGHT_SANDBOX,
    WEIGHT_SANDBOX_Q,
    WEIGHT_TESTS_COUNT,
    WEIGHT_TESTS_COUNT_Q,
    WEIGHT_TYPES,
    WEIGHT_TYPES_Q,
)
from .criteria import _score_external_tests
from .quality import QualityMetrics
from .types import WorkflowScore, WorkflowStep
from .workflow import score_workflow

__all__ = [
    "WorkflowStep",
    "WorkflowScore",
    "score_workflow",
    "DEFAULT_THRESHOLD",
    "FALLBACK_NO_EXTERNAL_TESTS_MAX",
    "WEIGHT_SANDBOX",
    "WEIGHT_EXTERNAL_TESTS",
    "WEIGHT_TESTS_COUNT",
    "WEIGHT_NAMING",
    "WEIGHT_TYPES",
    "STEP_CODER",
    "STEP_DEBUGGER",
    "QualityMetrics",
    "WEIGHT_QUALITY",
    "WEIGHT_SANDBOX_Q",
    "WEIGHT_EXTERNAL_TESTS_Q",
    "WEIGHT_TESTS_COUNT_Q",
    "WEIGHT_NAMING_Q",
    "WEIGHT_TYPES_Q",
    "QUALITY_REGRESSION_THRESHOLD",
    # Réexport pour compat test_scorer.py (import de privé)
    "_score_external_tests",
]
