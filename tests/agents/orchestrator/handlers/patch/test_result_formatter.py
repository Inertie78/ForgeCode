# tests/agents/orchestrator/handlers/patch/test_result_formatter.py

"""
Tests unitaires pour result_formatter.
"""

from __future__ import annotations

import json

from agents.orchestrator.handlers.patch.result_formatter import (
    format_patch_result,
)


# ---------------------------------------------------------------------------
# SUCCESS CASES
# ---------------------------------------------------------------------------

class TestFormatPatchResultSuccess:
    """Tests de succès."""
    
    def test_dict(self):
        """Sérialise un dict."""
        result = format_patch_result({"success": True})
        data = json.loads(result)
        
        assert data["success"] is True
    
    def test_string(self):
        """Sérialise une str."""
        result = format_patch_result("PATCH ACCEPTED")
        data = json.loads(result)
        
        assert data == "PATCH ACCEPTED"
    
    def test_list(self):
        """Sérialise une liste."""
        result = format_patch_result([1, 2, 3])
        data = json.loads(result)
        
        assert data == [1, 2, 3]
    
    def test_int(self):
        """Sérialise un int."""
        result = format_patch_result(42)
        data = json.loads(result)
        
        assert data == 42


# ---------------------------------------------------------------------------
# FALLBACK CASES
# ---------------------------------------------------------------------------

class TestFormatPatchResultFallback:
    """Tests de fallback."""
    
    def test_non_serializable(self):
        """Convertit en str si non sérialisable."""
        class Custom:
            def __str__(self):
                return "custom"
        
        result = format_patch_result(Custom())
        data = json.loads(result)
        
        assert data == {"result": "custom"}