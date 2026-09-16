# tests/agents/orchestrator/handlers/test/test_args_extractor.py

"""
Tests unitaires pour args_extractor.
"""

from __future__ import annotations

from agents.orchestrator.handlers.test.args_extractor import (
    extract_test_args,
)


# ---------------------------------------------------------------------------
# SUCCESS CASES
# ---------------------------------------------------------------------------

class TestExtractTestArgs:
    """Tests pour extract_test_args."""
    
    def test_from_args_key(self):
        """Extrait depuis step['args']."""
        step = {"args": {"path": ".", "timeout": 120}}
        
        result = extract_test_args(step)
        
        assert result == {"path": ".", "timeout": 120}
    
    def test_from_direct_keys(self):
        """Extrait depuis les clés directes."""
        step = {"path": ".", "timeout": 120}
        
        result = extract_test_args(step)
        
        assert result == {"path": ".", "timeout": 120}
    
    def test_direct_keys_priority(self):
        """Les clés directes ne remplacent PAS args."""
        step = {
            "args": {"path": "/from_args"},
            "path": "/from_direct",
        }
        
        result = extract_test_args(step)
        
        assert result["path"] == "/from_args"
    
    def test_empty_step(self):
        """Retourne un dict vide si pas d'args."""
        result = extract_test_args({})
        
        assert result == {}
    
    def test_args_none(self):
        """Gère args=None."""
        step = {"args": None, "path": "."}
        
        result = extract_test_args(step)
        
        assert result == {"path": "."}
    
    def test_empty_args_key(self):
        """Gère args={}."""
        step = {"args": {}, "path": "."}
        
        result = extract_test_args(step)
        
        assert result == {"path": "."}
    
    def test_only_known_direct_keys(self):
        """Ignore les clés directes inconnues."""
        step = {"unknown": "value", "path": "."}
        
        result = extract_test_args(step)
        
        assert "unknown" not in result
        assert result["path"] == "."