# tests/agents/specialized/planner/validators/test_ast_edit.py

"""Tests pour validators/ast_edit.py."""

from __future__ import annotations

import pytest

from agents.specialized.planner.validators.ast_edit import (
    validate_ast_edit,
)
from agents.specialized.planner.constants import (
    DEFAULT_LANGUAGE,
    DEFAULT_OPERATION,
)


class TestBasicValidation:
    def test_minimal_step(self, mock_logger):
        result = validate_ast_edit({}, [], mock_logger)
        
        assert result["type"] == "ast_edit"
        assert result["tool"] == "ast_edit"
        assert result["language"] == DEFAULT_LANGUAGE
        assert result["operation"] == DEFAULT_OPERATION
        assert isinstance(result["target"], dict)


class TestPathExtraction:
    def test_test_path_extraction(self, mock_logger):
        step = {"path": "123/test_abc/sample.py"}
        result = validate_ast_edit(step, [], mock_logger)
        
        assert result["path"] == "sample.py"
    
    def test_sample_py_normalization(self, mock_logger):
        step = {"path": "/tmp/xyz/sample.py"}
        result = validate_ast_edit(step, [], mock_logger)
        
        assert result["path"] == "sample.py"


class TestTargetNormalization:
    def test_replace_body_name_to_function(self, mock_logger):
        step = {
            "operation": "replace_body",
            "target": {"name": "foo", "body": "return 1"},
        }
        result = validate_ast_edit(step, [], mock_logger)
        
        assert result["target"]["function"] == "foo"
        assert result["target"]["new_body"] == "return 1"
        assert "name" not in result["target"]
        assert "body" not in result["target"]
    
    def test_non_dict_target(self, mock_logger):
        step = {"target": "some value"}
        result = validate_ast_edit(step, [], mock_logger)
        
        assert result["target"] == {"value": "some value"}
    
    def test_none_target(self, mock_logger):
        step = {"target": None}
        result = validate_ast_edit(step, [], mock_logger)
        
        assert result["target"] == {}


class TestLanguageAndOperation:
    def test_empty_language(self, mock_logger):
        step = {"language": ""}
        result = validate_ast_edit(step, [], mock_logger)
        
        assert result["language"] == DEFAULT_LANGUAGE
    
    def test_empty_operation(self, mock_logger):
        step = {"operation": ""}
        result = validate_ast_edit(step, [], mock_logger)
        
        assert result["operation"] == DEFAULT_OPERATION