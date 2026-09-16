# tests/agents/specialized/planner/validators/edit/test_search_tools.py

"""Tests pour validators/edit/search_tools.py."""

from __future__ import annotations

import pytest

from agents.specialized.planner.validators.edit.search_tools import (
    validate_search_in_files,
)


class TestSearchInFiles:
    def test_basic(self):
        step = {"query": "foo"}
        result = validate_search_in_files(step, "src")
        
        assert result["type"] == "search"
        assert result["tool"] == "search_in_files"
        assert result["query"] == "foo"
        assert result["path"] == "src"
    
    def test_pattern_fallback(self):
        step = {"pattern": "foo"}
        result = validate_search_in_files(step, None)
        
        assert result["query"] == "foo"
    
    def test_empty_query(self):
        step = {}
        result = validate_search_in_files(step, None)
        
        assert result["query"] == ""