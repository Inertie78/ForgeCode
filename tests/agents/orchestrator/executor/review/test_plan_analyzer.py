# tests/agents/orchestrator/executor/review/test_plan_analyzer.py

"""Tests pour review/plan_analyzer.py."""

from __future__ import annotations

import pytest

from agents.orchestrator.executor.review.plan_analyzer import (
    plan_has_edits,
)


class TestInvalidInput:
    @pytest.mark.parametrize("plan", [None, {}, [], "string", 42])
    def test_invalid(self, plan):
        assert plan_has_edits(plan) is False
    
    def test_steps_none(self):
        assert plan_has_edits({"steps": None}) is False
    
    def test_steps_not_list(self):
        assert plan_has_edits({"steps": "not a list"}) is False
    
    def test_empty_steps(self):
        assert plan_has_edits({"steps": []}) is False


class TestEditStepTypes:
    @pytest.mark.parametrize("step_type", ["edit", "ast_edit"])
    def test_edit_type(self, step_type):
        plan = {"steps": [{"type": step_type}]}
        assert plan_has_edits(plan) is True


class TestEditTools:
    @pytest.mark.parametrize("tool", [
        "write_file",
        "append_file",
        "delete_file",
        "create_directory",
        "generate_patch_from_instructions",
        "apply_patch",
        "edit_file",
        "ast_edit",
    ])
    def test_edit_tool(self, tool):
        plan = {"steps": [{"tool": tool}]}
        assert plan_has_edits(plan) is True


class TestNonEdit:
    def test_read_step(self):
        plan = {"steps": [{"type": "read"}]}
        assert plan_has_edits(plan) is False
    
    def test_list_step(self):
        plan = {"steps": [{"type": "list"}]}
        assert plan_has_edits(plan) is False
    
    def test_finish_step(self):
        plan = {"steps": [{"type": "finish"}]}
        assert plan_has_edits(plan) is False
    
    def test_mixed_contains_edit(self):
        plan = {
            "steps": [
                {"type": "read"},
                {"type": "edit"},
                {"type": "finish"},
            ]
        }
        assert plan_has_edits(plan) is True