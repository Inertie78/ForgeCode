# tests/agents/orchestrator/executor/errors/test_error_detector.py

"""Tests pour errors/error_detector.py."""

from __future__ import annotations

import pytest

from agents.orchestrator.executor.errors.error_detector import (
    result_has_error,
)


# ---------------------------------------------------------------------------
# NONE
# ---------------------------------------------------------------------------

class TestNone:
    def test_none_is_not_error(self):
        assert result_has_error(None) is False


# ---------------------------------------------------------------------------
# TOOL RESULT
# ---------------------------------------------------------------------------

class TestToolResult:
    def test_success_true(self, make_tool_result):
        result = make_tool_result(success=True)
        assert result_has_error(result) is False
    
    def test_success_false(self, make_tool_result):
        result = make_tool_result(success=False)
        assert result_has_error(result) is True


# ---------------------------------------------------------------------------
# STRING
# ---------------------------------------------------------------------------

class TestString:
    @pytest.mark.parametrize("value", [
        "",
        "  ",
        "ok",
        "success",
        "done",
    ])
    def test_not_error(self, value):
        assert result_has_error(value) is False
    
    @pytest.mark.parametrize("value", [
        "error: something failed",
        "failed: timeout",
        "failure: bad",
        "exception: crash",
        "error",
        "failed",
        "failure",
        "invalid",
    ])
    def test_is_error(self, value):
        assert result_has_error(value) is True


# ---------------------------------------------------------------------------
# DICT
# ---------------------------------------------------------------------------

class TestDict:
    def test_empty_dict(self):
        assert result_has_error({}) is False
    
    def test_success_true(self):
        assert result_has_error({"success": True}) is False
    
    def test_success_false(self):
        assert result_has_error({"success": False}) is True
    
    def test_error_key(self):
        assert result_has_error({"error": "boom"}) is True
    
    @pytest.mark.parametrize("status", [
        "failed", "failure", "error", "invalid",
    ])
    def test_status_error(self, status):
        assert result_has_error({"status": status}) is True
    
    @pytest.mark.parametrize("status", [
        "ok", "success", "done", "PASS",
    ])
    def test_status_ok(self, status):
        assert result_has_error({"status": status}) is False


# ---------------------------------------------------------------------------
# GENERIC OBJECT
# ---------------------------------------------------------------------------

class TestGeneric:
    def test_success_false(self):
        class Obj:
            success = False
        assert result_has_error(Obj()) is True
    
    def test_error_attr(self):
        class Obj:
            error = "boom"
        assert result_has_error(Obj()) is True
    
    def test_status_error(self):
        class Obj:
            status = "failed"
        assert result_has_error(Obj()) is True