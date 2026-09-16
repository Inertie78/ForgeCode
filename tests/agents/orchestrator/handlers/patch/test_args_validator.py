# tests/agents/orchestrator/handlers/patch/test_args_validator.py

"""
Tests unitaires pour args_validator.
"""

from __future__ import annotations

from agents.orchestrator.handlers.patch.args_validator import (
    validate_patch_args,
)


# ---------------------------------------------------------------------------
# SUCCESS CASES
# ---------------------------------------------------------------------------

class TestValidatePatchArgsSuccess:
    """Tests de succès."""
    
    def test_valid_args(self):
        """Accepte des args valides."""
        step = {
            "path": "hello.py",
            "instructions": "Change to f-string",
        }
        
        result = validate_patch_args(step)
        
        assert result.ok
        assert result.args.path == "hello.py"
        assert result.args.instructions == "Change to f-string"


# ---------------------------------------------------------------------------
# ERROR CASES
# ---------------------------------------------------------------------------

class TestValidatePatchArgsErrors:
    """Tests d'erreur."""
    
    def test_missing_path(self):
        """Rejette si path manquant."""
        step = {"instructions": "test"}
        
        result = validate_patch_args(step)
        
        assert not result.ok
        assert "path" in result.get_error().lower()
    
    def test_missing_instructions(self):
        """Rejette si instructions manquantes."""
        step = {"path": "hello.py"}
        
        result = validate_patch_args(step)
        
        assert not result.ok
    
    def test_empty_instructions(self):
        """Rejette si instructions vides."""
        step = {"path": "hello.py", "instructions": ""}
        
        result = validate_patch_args(step)
        
        assert not result.ok
    
    def test_non_string_instructions(self):
        """Rejette si instructions non-str."""
        step = {"path": "hello.py", "instructions": 123}
        
        result = validate_patch_args(step)
        
        assert not result.ok