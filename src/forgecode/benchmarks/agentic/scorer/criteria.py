# benchmarks/agentic/scorer/criteria.py

"""Critères de scoring multi-critères (tests, naming, types, externes)."""

from __future__ import annotations

import re
from typing import Any, Optional

from .constants import (
    _CLASS_NAME_RE_TEMPLATE,
    _DOCSTRING_RE,
    _TYPE_HINT_RE,
    FALLBACK_NO_EXTERNAL_TESTS_MAX,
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
from .quality import QualityMetrics
from .types import WorkflowStep


def _score_tests_count(code: str, tests: str, expected: dict[str, Any]) -> float:
    """Score [0, 1] du nombre de tests vs min_tests de la spec."""
    min_tests = expected.get("min_tests")
    if not min_tests:
        return 1.0

    n_tests = len(re.findall(r"^\s*def\s+test_\w+", tests, re.MULTILINE))
    if n_tests >= min_tests:
        return 1.0
    if n_tests == 0:
        return 0.0
    return n_tests / min_tests


def _score_naming(code: str, expected: dict[str, Any]) -> float:
    """
    Score [0, 1] du nom attendu (fonction OU classe).

    Si expected contient 'function_name', on cherche `def <name>(`.
    Si expected contient 'class_name', on cherche `class <name>`.
    Si les deux, on accepte que l'un des deux matche.
    """
    candidates: list[bool] = []

    fname = expected.get("function_name")
    if fname:
        candidates.append(
            bool(re.search(rf"\bdef\s+{re.escape(fname)}\s*\(", code))
        )

    cname = expected.get("class_name")
    if cname:
        candidates.append(
            bool(
                re.search(
                    _CLASS_NAME_RE_TEMPLATE.format(name=re.escape(cname)),
                    code,
                )
            )
        )

    if not candidates:
        return 1.0
    return 1.0 if any(candidates) else 0.0


def _score_types(code: str) -> float:
    """Score [0, 1] de présence de type hints ou docstring."""
    has_types = bool(_TYPE_HINT_RE.search(code))
    has_doc = bool(_DOCSTRING_RE.search(code))
    if has_types and has_doc:
        return 1.0
    if has_types or has_doc:
        return 0.5
    return 0.0


def _score_external_tests(
    external_passed: Optional[bool],
    external_score: Optional[float],
    expected: dict[str, Any],
) -> float:
    """
    Score [0, 1] des tests externes (vérité terrain).

    Contrat :
        - expected.external_tests absent ou vide → 0.0 (pénalité)
        - external_score disponible → ratio granulaire [0, 1]
        - sinon, fallback binaire sur external_passed
        - external_passed=None ET external_score=None → 0.0
    """
    ext = expected.get("external_tests")
    if not ext:
        return 0.0

    if external_score is not None:
        return max(0.0, min(1.0, external_score))

    return 1.0 if external_passed else 0.0


def _has_quality_spec(task: dict[str, Any]) -> bool:
    """True si la tâche déclare expected.quality."""
    expected = task.get("expected", {}) or {}
    return isinstance(expected.get("quality"), dict)


def _compute_score_final(
    final_step: Optional[WorkflowStep],
    task: dict[str, Any],
    quality_metrics: Optional[QualityMetrics] = None,
) -> tuple[bool, float]:
    """
    Calcule (success_final, score_final) à partir de l'étape finale.

    Si la tâche déclare expected.quality ET que quality_metrics est
    disponible, la dimension qualité est activée (25% du poids).
    Sinon, les poids historiques sont utilisés (rétrocompat stricte).
    """
    if final_step is None or final_step.sandbox is None:
        return False, 0.0

    expected = task.get("expected", {}) or {}
    sandbox = final_step.sandbox
    code = final_step.code or ""
    tests = task.get("_generated_tests", "") or ""

    c_sandbox = 1.0 if sandbox.passed else 0.0
    c_external = _score_external_tests(
        sandbox.external_passed,
        sandbox.external_score,
        expected,
    )
    c_tests = _score_tests_count(code, tests, expected)
    c_naming = _score_naming(code, expected)
    c_types = _score_types(code)

    use_quality = _has_quality_spec(task) and quality_metrics is not None

    if use_quality:
        c_quality = quality_metrics.score  # type: ignore[union-attr]
        score = (
            WEIGHT_SANDBOX_Q          * c_sandbox
            + WEIGHT_EXTERNAL_TESTS_Q * c_external
            + WEIGHT_QUALITY          * c_quality
            + WEIGHT_TESTS_COUNT_Q    * c_tests
            + WEIGHT_NAMING_Q         * c_naming
            + WEIGHT_TYPES_Q          * c_types
        )
    else:
        score = (
            WEIGHT_SANDBOX          * c_sandbox
            + WEIGHT_EXTERNAL_TESTS * c_external
            + WEIGHT_TESTS_COUNT    * c_tests
            + WEIGHT_NAMING         * c_naming
            + WEIGHT_TYPES          * c_types
        )

    if not expected.get("external_tests"):
        score = min(score, FALLBACK_NO_EXTERNAL_TESTS_MAX)

    return sandbox.passed, round(score, 3)
