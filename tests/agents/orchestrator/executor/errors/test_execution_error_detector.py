# tests/agents/orchestrator/executor/errors/test_execution_error_detector.py

"""Tests pour errors/execution_error_detector.py."""

from __future__ import annotations

import pytest

from agents.orchestrator.executor.errors.execution_error_detector import (
    result_has_execution_error,
)


class TestNone:
    def test_none(self):
        assert result_has_execution_error(None) is False


class TestToolResult:
    def test_execution_error_metadata(self, make_tool_result):
        result = make_tool_result(
            success=False,
            metadata={"execution_error": True},
        )
        assert result_has_execution_error(result) is True
    
    def test_error_type_in_execution_types(self, make_tool_result):
        result = make_tool_result(
            success=False,
            metadata={"error_type": "patch_application_failed"},
        )
        assert result_has_execution_error(result) is True
    
    def test_error_type_not_execution(self, make_tool_result):
        result = make_tool_result(
            success=False,
            metadata={"error_type": "some_other_error"},
        )
        assert result_has_execution_error(result) is True
    
    def test_success_true(self, make_tool_result):
        result = make_tool_result(success=True)
        assert result_has_execution_error(result) is False


class TestString:
    @pytest.mark.parametrize("value", [
        "exception: crash",
        "execution error: boom",
        "executor error: bad",
        "error: patch application failed",
        "patch application failed",
        "edit failed",
    ])
    def test_is_execution_error(self, value):
        assert result_has_execution_error(value) is True
    
    @pytest.mark.parametrize("value", ["", "ok", "success"])
    def test_not_execution_error(self, value):
        assert result_has_execution_error(value) is False


class TestDict:
    def test_execution_error_key(self):
        assert result_has_execution_error(
            {"execution_error": True}
        ) is True
    
    def test_error_type(self):
        assert result_has_execution_error(
            {"error_type": "patch_application_failed"}
        ) is True
    
    def test_patch_failed_string(self):
        assert result_has_execution_error(
            {"error": "patch application failed"}
        ) is True
    
    def test_ok(self):
        assert result_has_execution_error({"success": True}) is False