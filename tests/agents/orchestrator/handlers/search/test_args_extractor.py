# tests/agents/orchestrator/handlers/search/test_args_extractor.py

"""
Tests unitaires pour args_extractor.
"""

from __future__ import annotations

import json
from typing import Any, cast

import pytest

from agents.orchestrator.handlers.search.args_extractor import (
    SearchArgs,
    extract_search_args,
)


# ---------------------------------------------------------------------------
# HELPERS
# ---------------------------------------------------------------------------

def _assert_dict(
    result: SearchArgs | str,
) -> SearchArgs:
    """
    Aide Pylance à narrow le type.
    
    Vérifie que le résultat est bien un dict (SearchArgs)
    et non une erreur (str).
    """
    assert isinstance(result, dict)
    return cast(SearchArgs, result)


# ---------------------------------------------------------------------------
# SUCCESS CASES
# ---------------------------------------------------------------------------

class TestExtractSearchArgsSuccess:
    """Tests de succès."""
    
    def test_extract_with_query(self):
        """Extrait correctement une query."""
        step = {"query": "hello"}
        
        args = _assert_dict(extract_search_args(step))
        
        assert args["query"] == "hello"
        assert args["path"] == "."
        assert args["regex"] is False
        assert args["max_results"] == 50
    
    def test_extract_with_pattern(self):
        """Utilise 'pattern' si 'query' absent."""
        step = {"pattern": "hello"}
        
        args = _assert_dict(extract_search_args(step))
        
        assert args["query"] == "hello"
    
    def test_extract_with_text(self):
        """Utilise 'text' si 'query' et 'pattern' absents."""
        step = {"text": "hello"}
        
        args = _assert_dict(extract_search_args(step))
        
        assert args["query"] == "hello"
    
    def test_priority_query_over_pattern(self):
        """'query' a priorité sur 'pattern'."""
        step = {"query": "first", "pattern": "second"}
        
        args = _assert_dict(extract_search_args(step))
        
        assert args["query"] == "first"
    
    def test_priority_pattern_over_text(self):
        """'pattern' a priorité sur 'text'."""
        step = {"pattern": "first", "text": "second"}
        
        args = _assert_dict(extract_search_args(step))
        
        assert args["query"] == "first"
    
    def test_custom_path(self):
        """Respecte le path personnalisé."""
        step = {"query": "hello", "path": "/tmp"}
        
        args = _assert_dict(extract_search_args(step))
        
        assert args["path"] == "/tmp"
    
    def test_custom_regex(self):
        """Respecte le flag regex."""
        step = {"query": "h.*o", "regex": True}
        
        args = _assert_dict(extract_search_args(step))
        
        assert args["regex"] is True
    
    def test_custom_max_results(self):
        """Respecte max_results."""
        step = {"query": "hello", "max_results": 100}
        
        args = _assert_dict(extract_search_args(step))
        
        assert args["max_results"] == 100


# ---------------------------------------------------------------------------
# ERROR CASES
# ---------------------------------------------------------------------------

class TestExtractSearchArgsErrors:
    """Tests d'erreur."""
    
    def test_missing_query_returns_error_json(self):
        """Retourne un JSON d'erreur si query manquante."""
        step: dict[str, Any] = {}
        
        result = extract_search_args(step)
        
        assert isinstance(result, str)
        data = json.loads(result)
        assert "error" in data
    
    def test_empty_query_returns_error(self):
        """Retourne une erreur si query vide."""
        step = {"query": ""}
        
        result = extract_search_args(step)
        
        assert isinstance(result, str)
        data = json.loads(result)
        assert "error" in data
    
    def test_none_query_returns_error(self):
        """Retourne une erreur si query=None."""
        step: dict[str, Any] = {"query": None}
        
        result = extract_search_args(step)
        
        assert isinstance(result, str)
        data = json.loads(result)
        assert "error" in data