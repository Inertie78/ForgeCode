# tests/agents/specialized/planner/validators/edit/test_filesystem_tools.py

"""Tests pour validators/edit/filesystem_tools.py."""

from __future__ import annotations

import pytest

from agents.specialized.planner.validators.edit.filesystem_tools import (
    validate_create_directory,
    validate_delete_file,
    validate_list_files,
)
from agents.specialized.planner.constants import DEFAULT_PATH


class TestDeleteFile:
    def test_with_path(self):
        result = validate_delete_file({}, "a.py")
        
        assert result["tool"] == "delete_file"
        assert result["path"] == "a.py"
    
    def test_default_path(self):
        result = validate_delete_file({}, None)
        assert result["path"] == DEFAULT_PATH


class TestCreateDirectory:
    def test_with_path(self):
        result = validate_create_directory({}, "src")
        
        assert result["tool"] == "create_directory"
        assert result["path"] == "src"


class TestListFiles:
    def test_with_path(self):
        result = validate_list_files({}, "src")
        
        assert result["type"] == "list"
        assert result["tool"] == "list_files"