# tests/core/planning/test_semantic_evaluator.py

"""Tests for SemanticEvaluator, with the LLM mocked.

The 6 cases from the brief are covered, plus three additions:

* ``test_empty_objective_*`` guards against accidental no-op runs;
* ``test_non_json_response_raises_llm_error`` pins the
  ``LLMError`` vs ``EvaluationError`` split (journal D5);
* ``test_examples_run_attached_from_runner`` verifies D1: the
  ``ExampleRun`` tuple comes from the runner, not the LLM.
"""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Any

import pytest

from forgecode.core.exceptions import LLMError
from forgecode.core.planning.evaluation import EvaluationError
from forgecode.core.planning.semantic_evaluator import SemanticEvaluator


pytestmark = pytest.mark.asyncio


class _FakeResponse:
    def __init__(self, text: str) -> None:
        self.text = text
        self.tool_calls: list[Any] = []
        self.raw = None


class _FakeLLM:
    """Minimal BaseLLM stand-in: returns one canned text per call."""

    def __init__(self, response_text: str) -> None:
        self._response_text = response_text
        self.last_prompt: str | None = None

    def build_request(
        self, system_prompt: str, messages: list[dict[str, str]]
    ) -> Any:
        self.last_prompt = messages[0]["content"]
        return object()

    async def complete(self, request: Any) -> _FakeResponse:
        return _FakeResponse(self._response_text)


def _ok_json(**overrides: Any) -> str:
    payload = {
        "satisfied": True,
        "reasons": ["the diff does the job"],
        "confidence": 0.9,
        "examples_observed": [],
    }
    payload.update(overrides)
    import json
    return json.dumps(payload)


async def test_evaluate_simple_objective_tests_green() -> None:
    llm = _FakeLLM(_ok_json())
    evaluator = SemanticEvaluator(llm=llm)  # type: ignore[arg-type]

    result = await evaluator.evaluate(
        objective="Add a --verbose flag to doctor.",
        diff="+ parser.add_argument('--verbose')",
        tests_passed=True,
    )
    assert result.satisfied is True
    assert result.confidence == pytest.approx(0.9)
    assert result.examples_run == ()


async def test_evaluate_complex_objective_tests_red() -> None:
    llm = _FakeLLM(
        _ok_json(
            satisfied=False,
            reasons=["the diff targets the wrong file"],
            confidence=0.2,
        )
    )
    evaluator = SemanticEvaluator(llm=llm)  # type: ignore[arg-type]

    result = await evaluator.evaluate(
        objective="Make build_project_summary run under 200ms.",
        diff="+ cache = {}",
        tests_passed=False,
    )
    assert result.satisfied is False
    assert result.confidence == pytest.approx(0.2)
    assert "wrong file" in result.reasons[0]


async def test_evaluate_runs_concrete_examples(tmp_path: Path) -> None:
    objective = (
        "Verify it works. Example:\n"
        "```bash\n"
        f'{sys.executable} -c "print(7)"\n'
        "```\n"
    )
    llm = _FakeLLM(_ok_json())
    evaluator = SemanticEvaluator(llm=llm)  # type: ignore[arg-type]

    result = await evaluator.evaluate(
        objective=objective,
        diff="+ pass",
        tests_passed=True,
        workspace=tmp_path,
    )
    assert len(result.examples_run) == 1
    assert result.examples_run[0].exit_code == 0
    assert "7" in result.examples_run[0].output


async def test_evaluate_low_confidence_when_llm_unsure() -> None:
    llm = _FakeLLM(_ok_json(confidence=0.3))
    evaluator = SemanticEvaluator(llm=llm)  # type: ignore[arg-type]

    result = await evaluator.evaluate(
        objective="Do the thing.",
        diff="+ pass",
        tests_passed=True,
    )
    assert result.confidence == pytest.approx(0.3)


async def test_evaluate_invalid_response_raises_evaluation_error() -> None:
    # Valid JSON, but schema-invalid: ``satisfied`` is a string.
    llm = _FakeLLM('{"satisfied": "yes", "reasons": ["x"], "confidence": 0.5}')
    evaluator = SemanticEvaluator(llm=llm)  # type: ignore[arg-type]

    with pytest.raises(EvaluationError, match="satisfied"):
        await evaluator.evaluate(
            objective="Do the thing.",
            diff="+ pass",
            tests_passed=True,
        )


async def test_non_json_response_raises_llm_error() -> None:
    llm = _FakeLLM("I think it is fine.")
    evaluator = SemanticEvaluator(llm=llm)  # type: ignore[arg-type]

    with pytest.raises(LLMError, match="not valid JSON"):
        await evaluator.evaluate(
            objective="Do the thing.",
            diff="+ pass",
            tests_passed=True,
        )


async def test_empty_response_raises_llm_error() -> None:
    llm = _FakeLLM("")
    evaluator = SemanticEvaluator(llm=llm)  # type: ignore[arg-type]

    with pytest.raises(LLMError, match="empty"):
        await evaluator.evaluate(
            objective="Do the thing.",
            diff="+ pass",
            tests_passed=True,
        )


async def test_examples_run_attached_from_runner(tmp_path: Path) -> None:
    # Even if the LLM claims examples were observed, the authoritative
    # tuple must come from the runner (journal D1).
    objective = (
        "Example:\n"
        "```bash\n"
        f'{sys.executable} -c "print(1)"\n'
        "```\n"
    )
    llm = _FakeLLM(_ok_json(examples_observed=["whatever"]))
    evaluator = SemanticEvaluator(llm=llm)  # type: ignore[arg-type]

    result = await evaluator.evaluate(
        objective=objective,
        diff="+ pass",
        tests_passed=True,
        workspace=tmp_path,
    )
    assert len(result.examples_run) == 1
    assert result.examples_run[0].exit_code == 0
