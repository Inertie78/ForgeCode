# tests/agents/specialized/planner/validators/edit/test_git_tools.py

"""Tests pour validators/edit/git_tools.py."""

from __future__ import annotations

import pytest

from agents.specialized.planner.validators.edit.git_tools import (
    validate_git_diff,
    validate_git_status,
)
from agents.specialized.planner.constants import DEFAULT_PATH


class TestGitStatus:
    def test_with_path(self):
        result = validate_git_status({"path": "src"})
        
        assert result["tool"] == "git_status"
        assert result["path"] == "src"
    
    def test_default_path(self):
        result = validate_git_status({})
        
        assert result["path"] == DEFAULT_PATH


class TestGitDiff:
    def test_with_path(self):
        result = validate_git_diff({"path": "src"})
        
        assert result["tool"] == "git_diff"
        assert result["path"] == "src"
    
    def test_default_path(self):
        result = validate_git_diff({})
        
        assert result["path"] == DEFAULT_PATH