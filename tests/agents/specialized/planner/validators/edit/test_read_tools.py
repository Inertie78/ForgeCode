# tests/agents/specialized/planner/validators/edit/test_read_tools.py

"""Tests pour validators/edit/read_tools.py."""

from __future__ import annotations

import pytest

from agents.specialized.planner.validators.edit.read_tools import (
    validate_read_file,
)


class TestReadFile:
    def test_basic(self):
        result = validate_read_file({}, "a.py")
        
        assert result["type"] == "read"
        assert result["tool"] == "read_file"
        assert result["path"] == "a.py"
    
    def test_none_path(self):
        result = validate_read_file({}, None)
        
        assert result["path"] is None