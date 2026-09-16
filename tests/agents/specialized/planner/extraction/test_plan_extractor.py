# tests/agents/specialized/planner/extraction/test_plan_extractor.py

"""Tests pour extraction/plan_extractor.py."""

from __future__ import annotations

import pytest

from agents.specialized.planner.extraction.plan_extractor import (
    extract_plan,
)


class TestValidJson:
    def test_simple_json(self, mock_logger):
        text = '{"goal": "test", "steps": [{"type": "finish"}]}'
        result = extract_plan(text, "test", mock_logger)
        
        assert result["goal"] == "test"
        assert len(result["steps"]) == 1
    
    def test_json_with_markdown(self, mock_logger):
        text = '```json\n{"goal": "test", "steps": [{"type": "finish"}]}\n```'
        result = extract_plan(text, "test", mock_logger)
        
        assert result["goal"] == "test"


class TestInvalidInput:
    def test_empty_text(self, mock_logger):
        result = extract_plan("", "fallback goal", mock_logger)
        
        assert result == {"goal": "fallback goal", "steps": []}
    
    def test_none_text(self, mock_logger):
        result = extract_plan(None, "fallback goal", mock_logger)
        
        assert result == {"goal": "fallback goal", "steps": []}
    
    def test_invalid_json(self, mock_logger):
        result = extract_plan(
            "not valid json",
            "rename greet to say_hello",
            mock_logger,
        )
        
        # Doit utiliser le fallback intelligent
        assert "steps" in result
        assert len(result["steps"]) > 0


class TestJsonRegex:
    def test_json_in_middle(self, mock_logger):
        text = (
            "Some explanation.\n"
            '{"goal": "test", "steps": [{"type": "finish"}]}\n'
            "More text."
        )
        result = extract_plan(text, "test", mock_logger)
        
        assert result["goal"] == "test"