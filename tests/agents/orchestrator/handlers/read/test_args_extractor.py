# tests/agents/orchestrator/handlers/read/test_args_extractor.py

"""
Tests unitaires pour args_extractor.
"""

from __future__ import annotations

import json

from agents.orchestrator.handlers.read.args_extractor import (
    build_missing_path_error,
    extract_read_path,
)


# ---------------------------------------------------------------------------
# EXTRACT READ PATH
# ---------------------------------------------------------------------------

class TestExtractReadPath:
    """Tests pour extract_read_path."""
    
    def test_valid_path(self):
        """Extrait un path valide."""
        step = {"path": "hello.py"}
        
        result = extract_read_path(step)
        
        assert result == "hello.py"
    
    def test_missing_path(self):
        """Retourne None si path absent."""
        result = extract_read_path({})
        
        assert result is None
    
    def test_empty_path(self):
        """Retourne None si path vide."""
        step = {"path": ""}
        
        result = extract_read_path(step)
        
        assert result is None
    
    def test_none_path(self):
        """Retourne None si path=None."""
        step = {"path": None}
        
        result = extract_read_path(step)
        
        assert result is None
    
    def test_non_string_path(self):
        """Retourne None si path non-str."""
        step = {"path": 123}
        
        result = extract_read_path(step)
        
        assert result is None


# ---------------------------------------------------------------------------
# BUILD ERROR
# ---------------------------------------------------------------------------

class TestBuildMissingPathError:
    """Tests pour build_missing_path_error."""
    
    def test_returns_json_error(self):
        """Retourne un JSON d'erreur."""
        result = build_missing_path_error()
        
        data = json.loads(result)
        assert "error" in data
        assert "path" in data["error"].lower()