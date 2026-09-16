# tests/agents/specialized/planner/extraction/test_intelligent_fallback.py

"""Tests pour extraction/intelligent_fallback.py."""

from __future__ import annotations

import pytest

from agents.specialized.planner.extraction.intelligent_fallback import (
    build_intelligent_fallback,
)


class TestRenameDetection:
    def test_rename_pattern(self):
        result = build_intelligent_fallback(
            "", "rename greet to say_hello"
        )
        
        assert result["steps"][0]["operation"] == "rename_symbol"
        assert result["steps"][0]["target"]["symbol"] == "greet"
        assert result["steps"][0]["target"]["new_name"] == "say_hello"


class TestDeleteDetection:
    def test_delete_pattern(self):
        result = build_intelligent_fallback(
            "", "delete function foo"
        )
        
        assert result["steps"][0]["operation"] == "delete_function"
        assert result["steps"][0]["target"]["function"] == "foo"


class TestExtractDetection:
    def test_extract_pattern(self):
        result = build_intelligent_fallback(
            "", "extract function from module"
        )
        
        assert result["steps"][0]["operation"] == "extract_functions"


class TestFindSymbolDetection:
    def test_find_pattern(self):
        result = build_intelligent_fallback(
            "", "find symbol 'greet'"
        )
        
        assert result["steps"][0]["operation"] == "find_symbol"


class TestNoDetection:
    def test_no_match(self):
        result = build_intelligent_fallback(
            "some text", "random task"
        )
        
        assert result["steps"][0]["type"] == "analysis"


class TestFilePath:
    def test_extract_path(self):
        result = build_intelligent_fallback(
            "in /path/to/file.py", "rename greet"
        )
        
        # Le path doit être extrait
        assert ".py" in result["steps"][0]["path"]


class TestFinalSteps:
    def test_always_includes_review_test_finish(self):
        result = build_intelligent_fallback("", "rename greet to foo")
        
        types = [s["type"] for s in result["steps"]]
        assert "review" in types
        assert "test" in types
        assert "finish" in types