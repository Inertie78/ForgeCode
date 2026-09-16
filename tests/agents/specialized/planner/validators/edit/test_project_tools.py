# tests/agents/specialized/planner/validators/edit/test_project_tools.py

"""Tests pour validators/edit/project_tools.py."""

from __future__ import annotations

import pytest

from agents.specialized.planner.validators.edit.project_tools import (
    validate_find_symbol,
    validate_summarize_project,
)
from agents.specialized.planner.constants import DEFAULT_PATH


class TestSummarizeProject:
    def test_with_path(self):
        result = validate_summarize_project({}, "src")
        assert result["tool"] == "summarize_project"
        assert result["path"] == "src"
    
    def test_default_path(self):
        result = validate_summarize_project({}, None)
        assert result["path"] == DEFAULT_PATH


class TestFindSymbol:
    def test_with_symbol(self):
        result = validate_find_symbol({"symbol": "foo"}, "a.py")
        
        assert result["tool"] == "find_symbol"
        assert result["symbol"] == "foo"
    
    def test_missing_symbol(self):
        result = validate_find_symbol({}, "a.py")
        
        assert result["symbol"] == ""

