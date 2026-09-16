# tests/agents/orchestrator/executor/errors/test_edit_error_detector.py

"""Tests pour errors/edit_error_detector.py."""

from __future__ import annotations

import pytest

from agents.orchestrator.executor.errors.edit_error_detector import (
    edit_has_failed,
)


class TestNone:
    def test_none(self):
        assert edit_has_failed(None) is False


class TestToolResult:
    def test_success_false(self, make_tool_result):
        result = make_tool_result(success=False)
        assert edit_has_failed(result) is True
    
    def test_metadata_success_false(self, make_tool_result):
        result = make_tool_result(
            success=True,
            metadata={"success": False},
        )
        assert edit_has_failed(result) is True
    
    @pytest.mark.parametrize("status", ["ERROR", "FAILED", "FAILURE", "INVALID"])
    def test_metadata_status(self, status, make_tool_result):
        result = make_tool_result(
            success=True,
            metadata={"status": status},
        )
        assert edit_has_failed(result) is True
    
    def test_success_true(self, make_tool_result):
        result = make_tool_result(success=True)
        assert edit_has_failed(result) is False


class TestString:
    @pytest.mark.parametrize("value", [
        "error: patch failed",
        "failed: edit",
        "failure: bad",
        "exception: crash",
        "execution error: bad",
        "executor error: bad",
        "error",
        "failed",
        "failure",
        "invalid",
        "patch failed",
        "patch application failed",
        "edit failed",
    ])
    def test_is_edit_failure(self, value):
        assert edit_has_failed(value) is True
    
    @pytest.mark.parametrize("value", ["", "ok", "success"])
    def test_not_edit_failure(self, value):
        assert edit_has_failed(value) is False


class TestDict:
    def test_success_false(self):
        assert edit_has_failed({"success": False}) is True
    
    def test_error_key(self):
        assert edit_has_failed({"error": "boom"}) is True
    
    @pytest.mark.parametrize("status", ["ERROR", "FAILED", "FAILURE", "INVALID"])
    def test_status(self, status):
        assert edit_has_failed({"status": status}) is True
    
    def test_metadata_error(self):
        assert edit_has_failed(
            {"metadata": {"error": "boom"}}
        ) is True