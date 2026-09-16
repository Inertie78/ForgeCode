# tests/agents/specialized/planner/test_plan_validator.py

"""Tests pour plan_validator.py."""

from __future__ import annotations

import pytest

from agents.specialized.planner.plan_validator import (
    validate_plan,
    validate_step,
)


class TestValidateStep:
    def test_analysis(self, mock_logger):
        result = validate_step(
            {"type": "analysis", "content": "test"},
            [],
            mock_logger,
        )
        
        assert result["type"] == "analysis"    # ✅ Plus besoin d'assert is not None
    
    def test_unknown_type(self, mock_logger):
        result = validate_step({"type": "unknown"}, [], mock_logger)
        assert result == {}    # ✅ Dict vide au lieu de None
    
    def test_invalid_type(self, mock_logger):
        result = validate_step({"type": 42}, [], mock_logger)
        assert result == {}    # ✅ Dict vide au lieu de None


class TestValidatePlan:
    def test_empty_plan_fallback(self, mock_logger):
        plan = {"goal": "test"}
        result = validate_plan(plan, [], mock_logger)
        
        assert len(result["steps"]) == 5
        assert result["steps"][0]["type"] == "analysis"
    
    def test_fallback_with_allowed_paths(self, mock_logger):
        plan = {"goal": "test"}
        result = validate_plan(plan, ["a.py"], mock_logger)
        
        assert result["steps"][1]["tool"] == "generate_patch_from_instructions"
        assert result["steps"][1]["path"] == "a.py"
    
    def test_with_valid_steps(self, mock_logger):
        plan = {
            "goal": "test",
            "steps": [
                {"type": "analysis", "content": "test"},
                {"type": "finish"},
            ],
        }
        result = validate_plan(plan, [], mock_logger)
        
        assert len(result["steps"]) == 2
    
    def test_filters_invalid_steps(self, mock_logger):
        plan = {
            "goal": "test",
            "steps": [
                "not a dict",
                {"type": "analysis", "content": "ok"},
                {"type": "unknown"},
                {"type": "finish"},
            ],
        }
        result = validate_plan(plan, [], mock_logger)
        
        assert len(result["steps"]) == 2