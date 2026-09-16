# tests/agents/specialized/planner/context/test_failure_history.py

"""Tests pour context/failure_history.py."""

from __future__ import annotations

import pytest

from agents.specialized.planner.context.failure_history import (
    build_failure_history,
)


class TestNoContext:
    def test_none_ctx(self, mock_logger):
        result = build_failure_history(None, mock_logger)
        assert result == ""


class TestNoHistory:
    def test_empty_history(self, mock_logger, mock_ctx):
        mock_ctx.data = {"failure_history": []}
        result = build_failure_history(mock_ctx, mock_logger)
        assert result == ""


class TestWithHistory:
    def test_single_entry(self, mock_logger, mock_ctx):
        mock_ctx.data = {
            "failure_history": [
                {
                    "plan": "plan1",
                    "error": "err1",
                    "issues": ["i1", "i2"],
                },
            ]
        }
        result = build_failure_history(mock_ctx, mock_logger)
        
        assert "PREVIOUS ATTEMPTS" in result
        assert "Attempt 1" in result
        assert "plan1" in result
        assert "err1" in result
        assert "i1, i2" in result
    
    def test_max_recent(self, mock_logger, mock_ctx):
        mock_ctx.data = {
            "failure_history": [
                {"plan": f"plan{i}", "error": f"err{i}"}
                for i in range(10)
            ]
        }
        result = build_failure_history(mock_ctx, mock_logger)
        
        # Seuls les 3 derniers sont inclus
        assert result.count("### Attempt") == 3