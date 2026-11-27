# tests/core/planning/test_evaluation.py

"""Tests for evaluation dataclasses and the defensive JSON parser."""

from __future__ import annotations

import pytest

from forgecode.core.planning.evaluation import (
    EvaluationError,
    EvaluationResult,
    ExampleRun,
    evaluation_from_dict,
    parse_evaluation_json,
)


class TestEvaluationResult:
    def test_frozen_and_hashable(self) -> None:
        result = EvaluationResult(
            satisfied=True,
            reasons=("ok",),
            confidence=0.9,
            examples_run=(),
        )
        with pytest.raises(Exception):
            result.satisfied = False  # type: ignore[misc]
        hash(result)  # must not raise


class TestExampleRun:
    def test_frozen(self) -> None:
        run = ExampleRun(
            example="pytest", output="ok", exit_code=0, duration_ms=12
        )
        with pytest.raises(Exception):
            run.exit_code = 1  # type: ignore[misc]


class TestEvaluationFromDict:
    def test_minimal_valid(self) -> None:
        result = evaluation_from_dict(
            {"satisfied": True, "reasons": ["ok"], "confidence": 0.9}
        )
        assert result.satisfied is True
        assert result.reasons == ("ok",)
        assert result.confidence == pytest.approx(0.9)
        assert result.examples_run == ()

    def test_examples_observed_ignored(self) -> None:
        # The LLM may include ``examples_observed``; it is validated
        # but not stored (the authoritative ``examples_run`` comes
        # from the subprocess).
        result = evaluation_from_dict(
            {
                "satisfied": False,
                "reasons": ["missing"],
                "confidence": 0.3,
                "examples_observed": ["pytest -> FAIL"],
            }
        )
        assert result.examples_run == ()

    def test_missing_satisfied_raises(self) -> None:
        with pytest.raises(EvaluationError, match="satisfied"):
            evaluation_from_dict({"reasons": ["x"], "confidence": 0.5})

    def test_satisfied_wrong_type_raises(self) -> None:
        with pytest.raises(EvaluationError, match="satisfied"):
            evaluation_from_dict(
                {"satisfied": "yes", "reasons": ["x"], "confidence": 0.5}
            )

    def test_empty_reasons_raises(self) -> None:
        with pytest.raises(EvaluationError, match="reasons"):
            evaluation_from_dict(
                {"satisfied": True, "reasons": [], "confidence": 0.5}
            )

    def test_confidence_out_of_range_raises(self) -> None:
        with pytest.raises(EvaluationError, match="confidence"):
            evaluation_from_dict(
                {"satisfied": True, "reasons": ["x"], "confidence": 1.5}
            )

    def test_confidence_accepts_int(self) -> None:
        result = evaluation_from_dict(
            {"satisfied": True, "reasons": ["x"], "confidence": 1}
        )
        assert result.confidence == 1.0


class TestParseEvaluationJson:
    def test_valid_object(self) -> None:
        assert parse_evaluation_json('{"a": 1}') == {"a": 1}

    def test_non_object_raises(self) -> None:
        with pytest.raises(EvaluationError, match="JSON object"):
            parse_evaluation_json("[1, 2, 3]")

    def test_invalid_json_raises(self) -> None:
        with pytest.raises(EvaluationError, match="not valid JSON"):
            parse_evaluation_json("{not json")
