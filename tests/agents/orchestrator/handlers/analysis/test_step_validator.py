# tests/agents/orchestrator/handlers/analysis/test_step_validator.py

"""
Tests unitaires pour step_validator.
"""

from __future__ import annotations

import pytest

from agents.orchestrator.handlers.analysis.step_validator import (
    extract_content,
    validate_analysis_step,
)


# ---------------------------------------------------------------------------
# SUCCESS CASES
# ---------------------------------------------------------------------------

class TestValidateAnalysisStepSuccess:
    """Tests de succès."""
    
    def test_valid_step(self):
        """Accepte un step valide."""
        step = {"type": "analysis", "content": "hello"}
        
        result = validate_analysis_step(step)
        
        assert result["type"] == "analysis"
        assert result["content"] == "hello"
    
    def test_normalizes_content_to_str(self):
        """Normalise content en str."""
        step = {"type": "analysis", "content": 123}
        
        result = validate_analysis_step(step)
        
        assert result["content"] == "123"


# ---------------------------------------------------------------------------
# ERROR CASES
# ---------------------------------------------------------------------------

class TestValidateAnalysisStepErrors:
    """Tests d'erreur."""
    
    def test_not_dict(self):
        """Rejette un non-dict."""
        with pytest.raises(ValueError, match="must be a dict"):
            validate_analysis_step("not a dict")
    
    def test_wrong_type(self):
        """Rejette un type incorrect."""
        step = {"type": "edit", "content": "hello"}
        
        with pytest.raises(ValueError, match="received step type"):
            validate_analysis_step(step)
    
    def test_missing_type(self):
        """Rejette un step sans type."""
        step = {"content": "hello"}
        
        with pytest.raises(ValueError):
            validate_analysis_step(step)


# ---------------------------------------------------------------------------
# CONTENT EXTRACTION
# ---------------------------------------------------------------------------

class TestExtractContent:
    """Tests pour extract_content."""
    
    def test_extract_str(self):
        """Extrait un contenu str."""
        step = {"content": "hello"}
        
        assert extract_content(step) == "hello"
    
    def test_extract_non_str(self):
        """Convertit en str."""
        step = {"content": 123}
        
        assert extract_content(step) == "123"
    
    def test_missing_content(self):
        """Retourne une str vide si absent."""
        step = {}
        
        assert extract_content(step) == ""