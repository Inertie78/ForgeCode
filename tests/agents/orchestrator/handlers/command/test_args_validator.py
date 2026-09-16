# tests/agents/orchestrator/handlers/command/test_args_validator.py

"""
Tests unitaires pour args_validator.
"""

from __future__ import annotations

from agents.orchestrator.handlers.command.args_validator import (
    validate_required_args,
)


# ---------------------------------------------------------------------------
# RUN_COMMAND (required=["command"])
# ---------------------------------------------------------------------------

class TestValidateRunCommand:
    """Tests pour run_command."""
    
    def test_valid_with_command(self):
        """Valide si command présent."""
        args = {"command": "ls"}
        
        result = validate_required_args("run_command", args)
        
        assert result is None
    
    def test_invalid_without_command(self):
        """Erreur si command absent."""
        result = validate_required_args("run_command", {})
        
        assert result is not None
        assert "command" in result
    
    def test_invalid_with_none_command(self):
        """Erreur si command=None."""
        args = {"command": None}
        
        result = validate_required_args("run_command", args)
        
        assert result is not None


# ---------------------------------------------------------------------------
# RUN_TESTS (required=[])
# ---------------------------------------------------------------------------

class TestValidateRunTests:
    """Tests pour run_tests."""
    
    def test_valid_with_empty(self):
        """Valide même avec args vides."""
        result = validate_required_args("run_tests", {})
        
        assert result is None


# ---------------------------------------------------------------------------
# UNKNOWN TOOL
# ---------------------------------------------------------------------------

class TestValidateUnknownTool:
    """Tests pour un outil inconnu."""
    
    def test_valid_no_requirements(self):
        """Valide (pas de requis)."""
        result = validate_required_args("unknown_tool", {})
        
        assert result is None