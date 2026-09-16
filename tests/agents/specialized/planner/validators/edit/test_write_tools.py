# tests/agents/specialized/planner/validators/edit/test_write_tools.py

"""Tests pour validators/edit/write_tools.py."""

from __future__ import annotations

import pytest

from agents.specialized.planner.validators.edit.write_tools import (
    validate_append_file,
    validate_edit_file,
    validate_patch_instructions,
    validate_write_file,
)
from agents.specialized.planner.constants import (
    DEFAULT_APPEND_CONTENT,
    DEFAULT_INSTRUCTIONS,
)


class TestWriteFile:
    def test_new_file(self, mock_logger):
        step = {"new_content": "x=1"}
        result = validate_write_file(
            step, "new.py", [], mock_logger, is_new_file=True,
        )
        
        assert result["tool"] == "write_file"
        assert result["path"] == "new.py"
        assert result["new_content"] == "x=1"
    
    def test_existing_file(self, mock_logger):
        step = {"new_content": "x=1"}
        result = validate_write_file(
            step, "a.py", ["a.py"], mock_logger, is_new_file=False,
        )
        
        assert result["path"] == "a.py"


class TestEditFile:
    def test_basic(self, mock_logger):
        step = {"new_content": "x=1"}
        result = validate_edit_file(step, "a.py", ["a.py"], mock_logger)
        
        assert result["tool"] == "edit_file"
        assert result["new_content"] == "x=1"


class TestAppendFile:
    def test_with_content(self):
        step = {"content": "text"}
        result = validate_append_file(step, "a.py")
        
        assert result["tool"] == "append_file"
        assert result["content"] == "text"
    
    def test_empty_uses_default(self):
        step = {}
        result = validate_append_file(step, "a.py")
        
        assert result["content"] == DEFAULT_APPEND_CONTENT


class TestPatchInstructions:
    def test_with_instructions(self):
        step = {"instructions": "fix this"}
        result = validate_patch_instructions(step, "a.py")
        
        assert result["tool"] == "generate_patch_from_instructions"
        assert result["instructions"] == "fix this"
    
    def test_empty_uses_default(self):
        step = {}
        result = validate_patch_instructions(step, "a.py")
        
        assert result["instructions"] == DEFAULT_INSTRUCTIONS