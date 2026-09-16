# tests/agents/orchestrator/handlers/analysis/test_contract_validator.py

"""
Tests unitaires pour contract_validator.
"""

from __future__ import annotations

import pytest

from agents.orchestrator.handlers.analysis.contract_validator import (
    validate_analysis_result,
)


# ---------------------------------------------------------------------------
# SUCCESS CASES
# ---------------------------------------------------------------------------

class TestValidateAnalysisResultSuccess:
    """Tests de succès."""
    
    def test_valid_contract(self):
        """Accepte {'analysis': '...'}."""
        result = {"analysis": "some text"}
        
        validated = validate_analysis_result(result)
        
        assert validated["analysis"] == "some text"


# ---------------------------------------------------------------------------
# ERROR CASES
# ---------------------------------------------------------------------------

class TestValidateAnalysisResultErrors:
    """Tests d'erreur."""
    
    def test_not_dict(self):
        """Rejette un non-dict."""
        with pytest.raises(RuntimeError, match="invalid result"):
            validate_analysis_result("not a dict")
    
    def test_rejects_plan_with_steps(self):
        """Rejette un plan avec 'steps'."""
        result = {"analysis": "ok", "steps": []}
        
        with pytest.raises(RuntimeError, match="returned a plan"):
            validate_analysis_result(result)
    
    def test_rejects_plan_with_goal(self):
        """Rejette un plan avec 'goal'."""
        result = {"analysis": "ok", "goal": "..."}
        
        with pytest.raises(RuntimeError, match="returned a plan"):
            validate_analysis_result(result)
    
    def test_rejects_extra_keys(self):
        """Rejette un contrat avec des clés supplémentaires."""
        result = {"analysis": "ok", "extra": "no"}
        
        with pytest.raises(RuntimeError, match="invalid analysis contract"):
            validate_analysis_result(result)
    
    def test_rejects_non_string_analysis(self):
        """Rejette un analysis non-str."""
        result = {"analysis": 123}
        
        with pytest.raises(RuntimeError, match="non-string"):
            validate_analysis_result(result)
    
    def test_rejects_missing_analysis(self):
        """Rejette un contrat vide."""
        result = {}
        
        with pytest.raises(RuntimeError, match="invalid analysis contract"):
            validate_analysis_result(result)