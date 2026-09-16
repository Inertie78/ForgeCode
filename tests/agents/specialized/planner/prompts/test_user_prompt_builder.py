# tests/agents/specialized/planner/prompts/test_user_prompt_builder.py

"""Tests pour prompts/user_prompt_builder.py."""

from __future__ import annotations

import pytest

from agents.specialized.planner.prompts.user_prompt_builder import (
    build_user_prompt,
)


class TestBasicPrompt:
    def test_minimal_prompt(self, mock_logger):
        result = build_user_prompt(
            "rename foo", "- a.py", None, mock_logger,
        )
        
        assert "User request: rename foo" in result
        assert "a.py" in result


class TestSections:
    def test_includes_all_sections(self, mock_logger):
        result = build_user_prompt("test", "- a.py", None, mock_logger)
        
        assert "CRITICAL RULES:" in result
        assert "TOOL SELECTION RULES:" in result
        assert "Example for" in result
        assert "Return a valid JSON plan" in result


class TestFailureHistory:
    def test_with_ctx(self, mock_logger, mock_ctx):
        mock_ctx.data = {"failure_history": []}
        result = build_user_prompt("test", "", mock_ctx, mock_logger)
        
        # Ne doit pas planter
        assert "User request: test" in result