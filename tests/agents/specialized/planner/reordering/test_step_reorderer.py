# tests/agents/specialized/planner/reordering/test_step_reorderer.py

"""Tests pour reordering/step_reorderer.py."""

from __future__ import annotations

import pytest

from agents.specialized.planner.reordering import (
    reorder_steps,
)


class TestEmptyInput:
    def test_empty_list(self):
        assert reorder_steps([]) == []
    
    def test_none(self):
        assert reorder_steps(None) == []


class TestBasicOrdering:
    def test_read_edit_finish(self):
        steps = [
            {"type": "finish"},
            {"type": "edit", "tool": "write_file"},
            {"type": "read", "path": "a.py"},
        ]
        result = reorder_steps(steps)
        types = [s["type"] for s in result]
        
        assert types == ["read", "edit", "finish"]


class TestFinishAuto:
    def test_adds_finish_if_missing(self):
        steps = [{"type": "edit", "tool": "write_file"}]
        result = reorder_steps(steps)
        types = [s["type"] for s in result]
        
        assert "finish" in types


class TestReviewCondition:
    def test_no_review_without_edit(self):
        steps = [
            {"type": "read"},
            {"type": "review"},
        ]
        result = reorder_steps(steps)
        types = [s["type"] for s in result]
        
        assert "review" not in types
    
    def test_review_with_edit(self):
        steps = [
            {"type": "edit", "tool": "write_file"},
            {"type": "review"},
        ]
        result = reorder_steps(steps)
        types = [s["type"] for s in result]
        
        assert "review" in types


class TestAnalysisOrdering:
    def test_initial_vs_validation(self):
        steps = [
            {"type": "analysis", "content": "Check the tests"},
            {"type": "analysis", "content": "Initial analysis"},
            {"type": "edit", "tool": "write_file"},
        ]
        result = reorder_steps(steps)
        
        idx_initial = next(
            i for i, s in enumerate(result)
            if s.get("content") == "Initial analysis"
        )
        idx_edit = next(
            i for i, s in enumerate(result)
            if s["type"] == "edit"
        )
        idx_validation = next(
            i for i, s in enumerate(result)
            if s.get("content") == "Check the tests"
        )
        
        assert idx_initial < idx_edit < idx_validation


class TestFullOrder:
    def test_complete_ordering(self):
        steps = [
            {"type": "finish"},
            {"type": "review"},
            {"type": "edit", "tool": "write_file"},
            {"type": "test"},
            {"type": "read"},
            {"type": "list"},
            {"type": "search"},
            {"type": "analysis", "content": "initial"},
        ]
        result = reorder_steps(steps)
        types = [s["type"] for s in result]
        expected = [
            "read", "list", "search", "analysis",
            "edit", "test", "review", "finish",
        ]
        
        assert types == expected