# tests/agents/orchestrator/executor/debugger/test_normalizer.py

"""Tests pour debugger/normalizer.py."""

from __future__ import annotations

import json

import pytest

from agents.orchestrator.executor.debugger.normalizer import (
    normalize_debug_result,
)


class TestDict:
    def test_dict_passthrough(self):
        data = {"valid": True, "fix_applied": True}
        result = normalize_debug_result(data)
        
        assert result["valid"] is True
        assert result["fix_applied"] is True
    
    def test_dict_defaults(self):
        result = normalize_debug_result({})
        
        assert result["valid"] is True
        assert result["fix_required"] is True
        assert result["fix_applied"] is False


class TestToolResult:
    def test_tool_result_model_dump(self, make_tool_result):
        result = make_tool_result(
            success=True,
            output="ok",
        )
        normalized = normalize_debug_result(result)
        
        # Un ToolResult est converti via model_dump()
        # Le dict contient les clés: success, output, error, metadata
        assert "success" in normalized
        assert normalized["success"] is True


class TestString:
    def test_valid_json(self):
        value = json.dumps({"valid": False, "fix_applied": True})
        normalized = normalize_debug_result(value)
        
        assert normalized["valid"] is False
        assert normalized["fix_applied"] is True
    
    def test_invalid_json(self):
        normalized = normalize_debug_result("not json")
        
        assert normalized["valid"] is False
        assert "invalid JSON" in normalized["error"]
    
    def test_non_object_json(self):
        normalized = normalize_debug_result("[1, 2, 3]")
        
        assert normalized["valid"] is False
        assert "non-object" in normalized["error"]


class TestGeneric:
    def test_unsupported_type(self):
        normalized = normalize_debug_result(42)
        
        assert normalized["valid"] is False
        assert "unsupported" in normalized["error"]


class TestDefaults:
    def test_defaults_applied(self):
        result = normalize_debug_result({"custom": "value"})
        
        assert result["valid"] is True
        assert result["fix_required"] is True
        assert result["fix_applied"] is False
        assert result["custom"] == "value"