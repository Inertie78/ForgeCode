# tests/agents/specialized/planner/validators/edit/test_path_normalizer.py

"""Tests pour validators/edit/path_normalizer.py."""

from __future__ import annotations

import pytest

from agents.specialized.planner.validators.edit.path_normalizer import (
    normalize_edit_path,
)


class TestBasicNormalization:
    def test_workspace_prefix(self):
        assert normalize_edit_path("workspace/a.py") == "a.py"
    
    def test_dot_workspace_prefix(self):
        assert normalize_edit_path("./workspace/a.py") == "a.py"
    
    def test_absolute_path(self):
        assert normalize_edit_path("/a.py") == "a.py"
    
    def test_plain_path(self):
        assert normalize_edit_path("a.py") == "a.py"


class TestEdgeCases:
    def test_empty_path(self):
        assert normalize_edit_path("") == ""
    
    def test_none_path(self):
        assert normalize_edit_path(None) is None
    
    def test_non_string(self):
        assert normalize_edit_path(42) == 42