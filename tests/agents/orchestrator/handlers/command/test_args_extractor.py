# tests/agents/orchestrator/handlers/command/test_args_extractor.py

"""
Tests unitaires pour args_extractor.
"""

from __future__ import annotations

from agents.orchestrator.handlers.command.args_extractor import (
    extract_command_args,
)


# ---------------------------------------------------------------------------
# FORMAT EXPLICITE (step["args"])
# ---------------------------------------------------------------------------

class TestExtractFromArgsKey:
    """Tests avec step['args']."""
    
    def test_extract_command(self):
        """Extrait depuis step['args']."""
        step = {"args": {"command": "ls -la"}}
        
        result = extract_command_args(step)
        
        assert result == {"command": "ls -la"}
    
    def test_extract_multiple_args(self):
        """Extrait plusieurs args."""
        step = {"args": {"command": "ls", "timeout": 60}}
        
        result = extract_command_args(step)
        
        assert result == {"command": "ls", "timeout": 60}
    
    def test_args_key_priority(self):
        """step['args'] a priorité sur les clés directes."""
        step = {
            "args": {"command": "from_args"},
            "command": "from_direct",
        }
        
        result = extract_command_args(step)
        
        assert result["command"] == "from_args"


# ---------------------------------------------------------------------------
# FORMAT DIRECT
# ---------------------------------------------------------------------------

class TestExtractFromStep:
    """Tests avec clés directes."""
    
    def test_extract_direct_command(self):
        """Extrait une commande directe."""
        step = {"command": "ls -la"}
        
        result = extract_command_args(step)
        
        assert result == {"command": "ls -la"}
    
    def test_excludes_control_keys(self):
        """Exclut les clés de contrôle (type, tool, args)."""
        step = {
            "type": "execute",
            "tool": "run_command",
            "command": "ls",
        }
        
        result = extract_command_args(step)
        
        assert "type" not in result
        assert "tool" not in result
        assert "args" not in result
        assert result["command"] == "ls"
    
    def test_empty_step(self):
        """Retourne un dict vide si step vide."""
        result = extract_command_args({})
        
        assert result == {}
    
    def test_empty_args_key_fallback(self):
        """Si args={}, fallback sur les clés directes."""
        step = {"args": {}, "command": "ls"}
        
        result = extract_command_args(step)
        
        assert result == {"command": "ls"}