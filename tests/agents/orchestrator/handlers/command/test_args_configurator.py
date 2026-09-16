# tests/agents/orchestrator/handlers/command/test_args_configurator.py

"""
Tests unitaires pour args_configurator.
"""

from __future__ import annotations

from agents.orchestrator.handlers.command.args_configurator import (
    configure_args,
)


# ---------------------------------------------------------------------------
# RUN_COMMAND
# ---------------------------------------------------------------------------

class TestConfigureRunCommand:
    """Tests pour run_command."""
    
    def test_applies_defaults(self):
        """Applique les defaults."""
        args = {"command": "ls"}
        
        result = configure_args("run_command", {}, args)
        
        assert result["command"] == "ls"
        assert result["timeout"] == 30
        assert result["max_output"] == 8000
    
    def test_keeps_existing_values(self):
        """Conserve les valeurs existantes."""
        args = {"command": "ls", "timeout": 60}
        
        result = configure_args("run_command", {}, args)
        
        assert result["timeout"] == 60
    
    def test_filters_disallowed(self):
        """Filtre les arguments non autorisés."""
        args = {"command": "ls", "unknown": "value"}
        
        result = configure_args("run_command", {}, args)
        
        assert "unknown" not in result
        assert "command" in result
    
    def test_reads_from_step(self):
        """Cherche les valeurs manquantes dans le step."""
        step = {"timeout": 90}
        args = {"command": "ls"}
        
        result = configure_args("run_command", step, args)
        
        assert result["timeout"] == 90


# ---------------------------------------------------------------------------
# RUN_TESTS
# ---------------------------------------------------------------------------

class TestConfigureRunTests:
    """Tests pour run_tests."""
    
    def test_applies_defaults(self):
        """Applique les defaults."""
        args = {}
        
        result = configure_args("run_tests", {}, args)
        
        assert result["path"] == "."
        assert result["timeout"] == 120
        assert result["max_output"] == 8000
    
    def test_filters_disallowed(self):
        """Filtre les arguments non autorisés."""
        args = {"path": ".", "unknown": "value"}
        
        result = configure_args("run_tests", {}, args)
        
        assert "unknown" not in result


# ---------------------------------------------------------------------------
# UNKNOWN TOOL
# ---------------------------------------------------------------------------

class TestConfigureUnknownTool:
    """Tests pour un outil inconnu."""
    
    def test_keeps_all_args(self):
        """Garde tous les args si pas de config."""
        args = {"any": "value", "other": 123}
        
        result = configure_args("unknown_tool", {}, args)
        
        assert result == args