# tests/agents/orchestrator/handlers/list/test_args_extractor.py

"""
Tests unitaires pour args_extractor.
"""

from __future__ import annotations

from agents.orchestrator.handlers.list.args_extractor import (
    extract_list_args,
)


# ---------------------------------------------------------------------------
# SUCCESS CASES
# ---------------------------------------------------------------------------

class TestExtractListArgsSuccess:
    """Tests de succès."""
    
    def test_full_step(self):
        """Extrait tous les arguments."""
        step = {
            "path": "/tmp",
            "max_depth": 10,
            "include_dirs": True,
        }
        
        args = extract_list_args(step)
        
        assert args["path"] == "/tmp"
        assert args["max_depth"] == 10
        assert args["include_dirs"] is True
    
    def test_defaults(self):
        """Utilise les defaults si absent."""
        args = extract_list_args({})
        
        assert args["path"] == "."
        assert args["max_depth"] == 4
        assert args["include_dirs"] is False
    
    def test_invalid_path_type(self):
        """Utilise default si path n'est pas str."""
        step = {"path": 123}
        
        args = extract_list_args(step)
        
        assert args["path"] == "."
    
    def test_invalid_max_depth_type(self):
        """Utilise default si max_depth n'est pas int."""
        step = {"max_depth": "invalid"}
        
        args = extract_list_args(step)
        
        assert args["max_depth"] == 4
    
    def test_include_dirs_coercion(self):
        """Coerce include_dirs en bool."""
        step = {"include_dirs": 1}
        
        args = extract_list_args(step)
        
        assert args["include_dirs"] is True