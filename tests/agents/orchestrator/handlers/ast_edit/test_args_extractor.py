# tests/agents/orchestrator/handlers/ast_edit/test_args_extractor.py

"""
Tests unitaires pour args_extractor.
"""

from __future__ import annotations

from agents.orchestrator.handlers.ast_edit.args_extractor import (
    extract_ast_edit_args,
)


# ---------------------------------------------------------------------------
# SUCCESS CASES
# ---------------------------------------------------------------------------

class TestExtractAstEditArgsSuccess:
    """Tests de succès."""
    
    def test_full_step(self):
        """Extrait tous les arguments."""
        step = {
            "path": "hello.py",
            "language": "python",
            "operation": "rename_symbol",
            "target": {"symbol": "greet"},
        }
        
        args = extract_ast_edit_args(step)
        
        assert args is not None
        assert args["path"] == "hello.py"
        assert args["language"] == "python"
        assert args["operation"] == "rename_symbol"
        assert args["target"] == {"symbol": "greet"}
    
    def test_defaults(self):
        """Utilise les defaults."""
        step = {"path": "hello.py"}
        
        args = extract_ast_edit_args(step)
        
        assert args is not None
        assert args["language"] == "python"
        assert args["operation"] == ""
        assert args["target"] == {}
    
    def test_workspace_prefix_removed(self):
        """Retire le préfixe 'workspace/'."""
        step = {"path": "workspace/hello.py"}
        
        args = extract_ast_edit_args(step)
        
        assert args is not None
        assert args["path"] == "hello.py"
    
    def test_invalid_target_coerced(self):
        """Coerce target non-dict en {}."""
        step = {"path": "hello.py", "target": "invalid"}
        
        args = extract_ast_edit_args(step)
        
        assert args is not None
        assert args["target"] == {}


# ---------------------------------------------------------------------------
# ERROR CASES
# ---------------------------------------------------------------------------

class TestExtractAstEditArgsErrors:
    """Tests d'erreur."""
    
    def test_missing_path(self):
        """Retourne None si path manquant."""
        result = extract_ast_edit_args({})
        
        assert result is None
    
    def test_empty_path(self):
        """Retourne None si path vide."""
        result = extract_ast_edit_args({"path": ""})
        
        assert result is None
    
    def test_non_string_path(self):
        """Retourne None si path non-str."""
        result = extract_ast_edit_args({"path": 123})
        
        assert result is None