# tests/agents/specialized/planner/validators/test_analysis.py

"""Tests pour validators/analysis.py."""

from __future__ import annotations

import pytest

from agents.specialized.planner.validators.analysis import (
    validate_analysis,
)
from agents.specialized.planner.constants import (
    DEFAULT_ANALYSIS_CONTENT,
)


class TestBasicValidation:
    def test_normal_content(self):
        step = {"content": "My analysis"}
        result = validate_analysis(step)
        
        assert result["type"] == "analysis"
        assert result["content"] == "My analysis"
    
    def test_strips_whitespace(self):
        step = {"content": "  My analysis  "}
        result = validate_analysis(step)
        
        assert result["content"] == "My analysis"


class TestContentNormalization:
    def test_none_content(self):
        step = {"content": None}
        result = validate_analysis(step)
        
        assert result["content"] == DEFAULT_ANALYSIS_CONTENT
    
    def test_empty_content(self):
        step = {"content": ""}
        result = validate_analysis(step)
        
        assert result["content"] == DEFAULT_ANALYSIS_CONTENT
    
    def test_whitespace_only(self):
        step = {"content": "   \n\t   "}
        result = validate_analysis(step)
        
        assert result["content"] == DEFAULT_ANALYSIS_CONTENT
    
    def test_non_string_content(self):
        step = {"content": 42}
        result = validate_analysis(step)
        
        assert result["content"] == "42"
    
    def test_missing_content(self):
        step = {}
        result = validate_analysis(step)
        
        assert result["content"] == DEFAULT_ANALYSIS_CONTENT