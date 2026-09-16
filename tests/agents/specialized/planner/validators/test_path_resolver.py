# tests/agents/specialized/planner/validators/test_path_resolver.py

"""Tests pour validators/path_resolver.py."""

from __future__ import annotations

import pytest

from agents.specialized.planner.validators.path_resolver import (
    resolve_path,
)


class TestValidPath:
    def test_path_in_allowed(self, mock_logger):
        result = resolve_path("a.py", ["a.py", "b.py"], mock_logger, "edit")
        
        assert result == "a.py"
        assert not mock_logger.debug.called


class TestInvalidPath:
    def test_path_not_in_allowed(self, mock_logger):
        result = resolve_path("c.py", ["a.py", "b.py"], mock_logger, "edit")
        
        assert result == "a.py"
        assert mock_logger.debug.called


class TestEmptyAllowedPaths:
    def test_no_allowed_paths(self, mock_logger):
        result = resolve_path("any.py", [], mock_logger, "edit")
        
        assert result == "any.py"


class TestNonePath:
    def test_none_path_with_allowed(self, mock_logger):
        result = resolve_path(None, ["a.py"], mock_logger, "edit")
        
        assert result == "a.py"