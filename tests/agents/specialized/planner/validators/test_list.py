# tests/agents/specialized/planner/validators/test_list.py

"""Tests pour validators/list.py."""

from __future__ import annotations

import pytest

from agents.specialized.planner.validators.list import (
    validate_list,
)
from agents.specialized.planner.constants import (
    DEFAULT_MAX_DEPTH,
    DEFAULT_PATH,
)


class TestBasicValidation:
    def test_normal_list(self, mock_logger):
        step = {"path": "src"}
        result = validate_list(step, [], mock_logger)
        
        assert result["type"] == "list"
        assert result["tool"] == "list_files"
        assert result["path"] == "src"
        assert result["max_depth"] == DEFAULT_MAX_DEPTH
        assert result["include_dirs"] is False


class TestDefaults:
    def test_missing_path(self, mock_logger):
        step = {}
        result = validate_list(step, [], mock_logger)
        
        assert result["path"] == DEFAULT_PATH
    
    def test_none_path(self, mock_logger):
        step = {"path": None}
        result = validate_list(step, [], mock_logger)
        
        assert result["path"] == DEFAULT_PATH


class TestCustomOptions:
    def test_max_depth(self, mock_logger):
        step = {"max_depth": 10}
        result = validate_list(step, [], mock_logger)
        
        assert result["max_depth"] == 10
    
    def test_include_dirs(self, mock_logger):
        step = {"include_dirs": True}
        result = validate_list(step, [], mock_logger)
        
        assert result["include_dirs"] is True