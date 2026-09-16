# tests/agents/specialized/planner/validators/test_read.py

"""Tests pour validators/read.py."""

from __future__ import annotations

import pytest

from agents.specialized.planner.validators.read import (
    validate_read,
)


class TestBasicValidation:
    def test_with_path(self, mock_logger):
        step = {"path": "a.py"}
        result = validate_read(step, ["a.py"], mock_logger)
        
        assert result["type"] == "read"
        assert result["tool"] == "read_file"
        assert result["path"] == "a.py"
        assert result["skip_review"] is True


class TestPathNormalization:
    def test_workspace_prefix(self, mock_logger):
        step = {"path": "workspace/a.py"}
        result = validate_read(step, [], mock_logger)
        
        assert result["path"] == "a.py"
    
    def test_dot_workspace_prefix(self, mock_logger):
        step = {"path": "./workspace/a.py"}
        result = validate_read(step, [], mock_logger)
        
        assert result["path"] == "a.py"
    
    def test_absolute_path(self, mock_logger):
        step = {"path": "/a.py"}
        result = validate_read(step, [], mock_logger)
        
        assert result["path"] == "a.py"


class TestMissingPath:
    def test_uses_first_allowed(self, mock_logger):
        step = {}
        result = validate_read(step, ["first.py", "second.py"], mock_logger)
        
        assert result["path"] == "first.py"
        assert mock_logger.warning.called
    
    def test_uses_default_when_no_allowed(self, mock_logger):
        step = {}
        result = validate_read(step, [], mock_logger)
        
        assert result["path"] == "."
        assert mock_logger.warning.called