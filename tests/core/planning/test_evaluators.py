# tests/core/planning/test_evaluators.py

"""Tests des évaluateurs (NullEvaluator)."""
from __future__ import annotations

import pytest

from forgecode.core.planning.evaluators import NullEvaluator


class TestNullEvaluator:
    @pytest.mark.asyncio
    async def test_always_satisfied(self):
        ev = NullEvaluator()
        result = await ev.evaluate(
            objective="test",
            diff="",
            tests_passed=False,  # même si les tests échouent
            workspace=None,
        )
        assert result.satisfied is True
        assert result.confidence == 1.0
        assert result.examples_run == ()

    @pytest.mark.asyncio
    async def test_reasons_documented(self):
        ev = NullEvaluator()
        result = await ev.evaluate(
            objective="x", diff="", tests_passed=False, workspace=None,
        )
        assert "auto mode" in result.reasons[0]
