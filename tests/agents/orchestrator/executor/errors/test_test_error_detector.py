# tests/agents/orchestrator/executor/errors/test_test_error_detector.py

"""Tests pour errors/test_error_detector.py."""

from __future__ import annotations

import pytest

from forgecode.agents.orchestrator.executor.errors.failure_detector import (
    did_test_fail,
)


class TestNone:
    def test_none(self):
        assert did_test_fail(None) is False


class TestStatusPriority:
    """Le statut explicite est prioritaire sur success."""

    def test_status_pass(self, make_tool_result):
        result = make_tool_result(
            success=False,
            metadata={"status": "PASS"},
        )
        assert did_test_fail(result) is False

    def test_status_no_tests(self, make_tool_result):
        result = make_tool_result(
            success=False,
            metadata={"status": "NO_TESTS"},
        )
        # Bug B : NO_TESTS = échec de vérification (0 test collecté)
        assert did_test_fail(result) is True

    def test_status_fail(self, make_tool_result):
        result = make_tool_result(
            success=True,
            metadata={"status": "FAIL"},
        )
        assert did_test_fail(result) is True


class TestToolResultFallback:
    def test_success_false(self, make_tool_result):
        result = make_tool_result(success=False)
        assert did_test_fail(result) is True

    def test_success_true(self, make_tool_result):
        result = make_tool_result(success=True)
        assert did_test_fail(result) is False


class TestSummary:
    def test_summary_status_pass(self, make_tool_result):
        result = make_tool_result(
            success=False,
            output={"summary": {"status": "PASS"}},
        )
        assert did_test_fail(result) is False

    def test_summary_zero_tests(self, make_tool_result):
        result = make_tool_result(
            success=False,
            output={"summary": {"tests": 0}},
        )
        # Bug B : 0 test = échec de vérification
        assert did_test_fail(result) is True

    def test_summary_failed_positive(self, make_tool_result):
        result = make_tool_result(
            success=True,
            output={"summary": {"failed": 3}},
        )
        assert did_test_fail(result) is True

    def test_summary_errors_positive(self, make_tool_result):
        result = make_tool_result(
            success=True,
            output={"summary": {"errors": 2}},
        )
        assert did_test_fail(result) is True


class TestString:
    @pytest.mark.parametrize("value", [
        "",
        "no tests ran",
        "5 passed",
    ])
    def test_not_failed(self, value):
        assert did_test_fail(value) is False

    @pytest.mark.parametrize("value", [
        "failed",
        "failure",
        "error",
        "tests failed",
        "failed: 3 tests",
        "error: something",
    ])
    def test_failed(self, value):
        assert did_test_fail(value) is True


class TestDict:
    def test_status_pass(self):
        assert did_test_fail({"status": "PASS"}) is False

    def test_status_fail(self):
        assert did_test_fail({"status": "FAIL"}) is True

    def test_metadata_status(self):
        assert did_test_fail(
            {"metadata": {"status": "FAIL"}}
        ) is True
