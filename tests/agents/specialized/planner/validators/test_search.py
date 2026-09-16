# tests/agents/specialized/planner/validators/test_search.py

"""Tests pour validators/search.py."""

from __future__ import annotations

import pytest

from agents.specialized.planner.validators.search import (
    validate_search,
)


class TestBasicValidation:
    def test_normal_search(self, mock_logger):
        step = {"path": "a.py", "query": "hello"}
        result = validate_search(step, ["a.py"], mock_logger)
        
        assert result["type"] == "search"
        assert result["tool"] == "search_in_files"
        assert result["path"] == "a.py"
        assert result["query"] == "hello"
        assert result["regex"] is False
        assert result["max_results"] == 50


class TestQueryExtraction:
    def test_pattern_fallback(self, mock_logger):
        step = {"pattern": "hello"}
        result = validate_search(step, [], mock_logger)
        
        assert result["query"] == "hello"
    
    def test_text_fallback(self, mock_logger):
        step = {"text": "hello"}
        result = validate_search(step, [], mock_logger)
        
        assert result["query"] == "hello"
    
    def test_empty_query_uses_default(self, mock_logger):
        step = {}
        result = validate_search(step, [], mock_logger)
        
        assert result["query"] == "."


class TestCustomOptions:
    def test_regex_true(self, mock_logger):
        step = {"query": ".*", "regex": True}
        result = validate_search(step, [], mock_logger)
        
        assert result["regex"] is True
    
    def test_max_results(self, mock_logger):
        step = {"query": "x", "max_results": 10}
        result = validate_search(step, [], mock_logger)
        
        assert result["max_results"] == 10