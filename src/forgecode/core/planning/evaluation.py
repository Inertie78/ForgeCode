# core/planning/evaluation.py

"""Evaluation structures for the semantic evaluator.

This module defines the frozen result types produced by
:class:`~forgecode.core.planning.semantic_evaluator.SemanticEvaluator`,
plus the JSON schema and the defensive parser shared with the prompt
template.

The design mirrors :mod:`forgecode.core.planning.plan`: dataclasses
are frozen, collections are tuples, and the parser raises a dedicated
error (``EvaluationError``) instead of letting bad data through.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from typing import Any

from forgecode.core.exceptions import ForgeCodeError


# ---------------------------------------------------------------------------
# JSON schema (single source of truth, injected into the prompt)
# ---------------------------------------------------------------------------

_EVAL_SCHEMA = """\
{
  "satisfied": true | false,
  "reasons": ["<one specific reason>", ...],
  "confidence": <float in [0.0, 1.0]>,
  "examples_observed": ["<PASS|FAIL: <example> -> <short output>>", ...]
}
"""


# ---------------------------------------------------------------------------
# Errors
# ---------------------------------------------------------------------------

class EvaluationError(ForgeCodeError):
    """Raised when an evaluation payload is structurally invalid.

    Transport-level failures (empty LLM response, non-JSON text) are
    reported as :class:`~forgecode.core.exceptions.LLMError` by the
    caller; this error is reserved for schema violations.
    """


# ---------------------------------------------------------------------------
# Data structures
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class ExampleRun:
    """Outcome of executing one concrete example.

    Attributes:
        example: The command as extracted from the objective.
        output: Combined stdout/stderr, already truncated.
        exit_code: Process exit code (``-1`` for timeout/launch
            failure, so that ``0`` unambiguously means success).
        duration_ms: Wall-clock duration in milliseconds.
    """

    example: str
    output: str
    exit_code: int
    duration_ms: int


@dataclass(frozen=True)
class EvaluationResult:
    """Verdict produced by :class:`SemanticEvaluator`.

    Attributes:
        satisfied: Whether the diff demonstrably achieves the
            objective. Tests passing is necessary but not sufficient.
        reasons: At least one human-readable reason. Never empty.
        confidence: Self-reported confidence in ``[0.0, 1.0]``.
        examples_run: Concrete examples that were executed, in
            extraction order. Empty when the objective contained no
            runnable example.
    """

    satisfied: bool
    reasons: tuple[str, ...]
    confidence: float
    examples_run: tuple[ExampleRun, ...]


# ---------------------------------------------------------------------------
# Field validators
# ---------------------------------------------------------------------------

def _validate_satisfied(data: dict[str, Any]) -> bool:
    """Validate and return ``data['satisfied']``."""
    if "satisfied" not in data:
        raise EvaluationError("missing field 'satisfied'")
    value = data["satisfied"]
    if not isinstance(value, bool):
        raise EvaluationError(
            f"'satisfied' must be a boolean, got {type(value).__name__}"
        )
    return value


def _validate_reasons(data: dict[str, Any]) -> tuple[str, ...]:
    """Validate and return ``data['reasons']`` as a tuple."""
    if "reasons" not in data:
        raise EvaluationError("missing field 'reasons'")
    raw = data["reasons"]
    if not isinstance(raw, list) or not raw:
        raise EvaluationError("'reasons' must be a non-empty list")
    reasons: list[str] = []
    for index, reason in enumerate(raw):
        if not isinstance(reason, str) or not reason.strip():
            raise EvaluationError(
                f"'reasons[{index}]' must be a non-empty string"
            )
        reasons.append(reason)
    return tuple(reasons)


def _validate_confidence(data: dict[str, Any]) -> float:
    """Validate and return ``data['confidence']`` as a float in [0, 1]."""
    if "confidence" not in data:
        raise EvaluationError("missing field 'confidence'")
    value = data["confidence"]
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise EvaluationError(
            f"'confidence' must be a number, got {type(value).__name__}"
        )
    confidence = float(value)
    if not 0.0 <= confidence <= 1.0:
        raise EvaluationError(
            f"'confidence' must be in [0.0, 1.0], got {confidence}"
        )
    return confidence


def _validate_examples_observed(data: dict[str, Any]) -> tuple[str, ...]:
    """Validate ``data['examples_observed']`` (optional, default empty).

    The result is informational only: the authoritative
    ``ExampleRun`` tuple is supplied by the caller, not parsed from
    the LLM response.
    """
    raw = data.get("examples_observed", [])
    if not isinstance(raw, list):
        raise EvaluationError("'examples_observed' must be a list")
    for index, observed in enumerate(raw):
        if not isinstance(observed, str):
            raise EvaluationError(
                f"'examples_observed[{index}]' must be a string"
            )
    return tuple(raw)


# ---------------------------------------------------------------------------
# Parsing / validation
# ---------------------------------------------------------------------------

def evaluation_from_dict(data: dict[str, Any]) -> EvaluationResult:
    """Build an :class:`EvaluationResult` from a parsed JSON object.

    Validation is manual (no pydantic) to stay consistent with the
    rest of ``core/planning``. The first violation raises
    :class:`EvaluationError` with the offending field and value.

    Args:
        data: The ``dict`` returned by ``json.loads`` on the LLM
            response.

    Returns:
        A frozen :class:`EvaluationResult`.

    Raises:
        EvaluationError: If a field is missing, has the wrong type,
            or is out of range.
    """
    if not isinstance(data, dict):
        raise EvaluationError(
            f"evaluation payload must be a JSON object, got {type(data).__name__}"
        )

    satisfied = _validate_satisfied(data)
    reasons = _validate_reasons(data)
    confidence = _validate_confidence(data)
    # Validated for shape, then discarded: see docstring of
    # ``_validate_examples_observed``.
    _validate_examples_observed(data)

    return EvaluationResult(
        satisfied=satisfied,
        reasons=reasons,
        confidence=confidence,
        examples_run=(),
    )


def parse_evaluation_json(text: str) -> dict[str, Any]:
    """Parse ``text`` as a single JSON object.

    Args:
        text: Raw LLM response.

    Returns:
        The parsed ``dict``.

    Raises:
        EvaluationError: If ``text`` is not a JSON object.
    """
    try:
        data = json.loads(text)
    except json.JSONDecodeError as exc:
        raise EvaluationError(
            f"LLM response is not valid JSON: {exc.msg} at position {exc.pos}"
        ) from exc
    if not isinstance(data, dict):
        raise EvaluationError(
            f"LLM response must be a JSON object, got {type(data).__name__}"
        )
    return data
