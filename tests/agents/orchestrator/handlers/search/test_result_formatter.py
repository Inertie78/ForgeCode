# tests/agents/orchestrator/handlers/search/test_result_formatter.py

"""
Tests unitaires pour result_formatter.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from typing import Any

import pytest

from agents.orchestrator.handlers.search.result_formatter import (
    format_search_result,
)


# ---------------------------------------------------------------------------
# FIXTURES
# ---------------------------------------------------------------------------

@dataclass
class MockToolResult:
    """Mock de ToolResult."""
    success: bool
    output: Any = None
    error: str | None = None


@pytest.fixture
def args():
    return {
        "path": ".",
        "query": "hello",
        "regex": False,
        "max_results": 50,
    }


# ---------------------------------------------------------------------------
# EXCEPTION CASES
# ---------------------------------------------------------------------------

class TestFormatException:
    """Tests pour les exceptions."""
    
    def test_exception_returns_error_json(self, args):
        """Une exception produit un JSON d'erreur."""
        exc = RuntimeError("boom")
        
        result = format_search_result(exc, args)
        data = json.loads(result)
        
        assert data["error"] == "boom"
        assert data["path"] == "."
        assert data["query"] == "hello"


# ---------------------------------------------------------------------------
# LEGACY CASES
# ---------------------------------------------------------------------------

class TestFormatLegacy:
    """Tests pour les résultats legacy (sans 'success')."""
    
    def test_legacy_dict_returns_success(self, args):
        """Un dict sans 'success' est considéré comme un succès."""
        legacy = {"matches": ["a"]}
        
        result = format_search_result(legacy, args)
        data = json.loads(result)
        
        assert data["success"] is True
        assert data["matches"] == ["a"]


# ---------------------------------------------------------------------------
# FAILURE CASES
# ---------------------------------------------------------------------------

class TestFormatFailure:
    """Tests pour les échecs."""
    
    def test_failed_result_returns_error(self, args):
        """Un résultat avec success=False produit une erreur."""
        result_obj = MockToolResult(
            success=False,
            error="search failed",
        )
        
        result = format_search_result(result_obj, args)
        data = json.loads(result)
        
        assert data["error"] == "search failed"


# ---------------------------------------------------------------------------
# SUCCESS CASES
# ---------------------------------------------------------------------------

class TestFormatSuccess:
    """Tests pour les succès."""
    
    def test_empty_list_returns_no_matches(self, args):
        """Une liste vide retourne 'No matches found'."""
        result_obj = MockToolResult(success=True, output=[])
        
        result = format_search_result(result_obj, args)
        data = json.loads(result)
        
        assert data["success"] is True
        assert data["count"] == 0
        assert "No matches found" in data["formatted"]
    
    def test_non_list_output(self, args):
        """Un output non-liste est retourné tel quel."""
        result_obj = MockToolResult(
            success=True,
            output={"key": "value"},
        )
        
        result = format_search_result(result_obj, args)
        data = json.loads(result)
        
        assert data["success"] is True
        assert data["matches"] == {"key": "value"}
    
    def test_list_with_matches(self, args):
        """Une liste remplie formate correctement."""
        matches = [
            {"file": "a.py", "line": 1, "content": "hello"},
            {"file": "b.py", "line": 2, "content": "world"},
        ]
        result_obj = MockToolResult(success=True, output=matches)
        
        result = format_search_result(result_obj, args)
        data = json.loads(result)
        
        assert data["success"] is True
        assert data["count"] == 2
        assert "Matches for 'hello' in ." in data["formatted"]
        assert "📄 a.py:1: hello" in data["formatted"]
        assert "📄 b.py:2: world" in data["formatted"]