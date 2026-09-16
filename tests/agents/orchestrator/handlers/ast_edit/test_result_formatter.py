# tests/agents/orchestrator/handlers/ast_edit/test_result_formatter.py

"""
Tests unitaires pour result_formatter.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from typing import Any

import pytest

from agents.orchestrator.handlers.ast_edit.args_extractor import (
    AstEditArgs,
    extract_ast_edit_args,
)
from agents.orchestrator.handlers.ast_edit.result_formatter import (
    format_ast_result,
)


# ---------------------------------------------------------------------------
# FIXTURES
# ---------------------------------------------------------------------------

@dataclass
class MockToolResult:
    """Mock de ToolResult."""
    success: bool
    output: Any = None
    error: str | None = None


# ---------------------------------------------------------------------------
# HELPERS
# ---------------------------------------------------------------------------

def _extract_args_or_fail(
    step: dict[str, Any],
) -> AstEditArgs:
    """
    Extrait les args en garantissant un AstEditArgs.
    
    Aide Pylance à narrower le type retourné.
    """
    args = extract_ast_edit_args(step)
    assert args is not None, f"Invalid step: {step}"
    return args


@pytest.fixture
def basic_args() -> AstEditArgs:
    """Arguments de base."""
    return _extract_args_or_fail({"path": "hello.py"})


# ---------------------------------------------------------------------------
# EXCEPTION CASES
# ---------------------------------------------------------------------------

class TestFormatException:
    """Tests pour les exceptions."""
    
    def test_exception(self, basic_args):
        """Une exception produit un JSON d'erreur."""
        exc = RuntimeError("boom")
        
        result = format_ast_result(exc, basic_args)
        data = json.loads(result)
        
        assert data["error"] == "boom"
        assert data["path"] == "hello.py"


# ---------------------------------------------------------------------------
# LEGACY CASES
# ---------------------------------------------------------------------------

class TestFormatLegacy:
    """Tests pour les résultats legacy."""
    
    def test_legacy(self, basic_args):
        """Un résultat sans 'success' est un succès."""
        result = format_ast_result({"data": "..."}, basic_args)
        data = json.loads(result)
        
        assert data["success"] is True


# ---------------------------------------------------------------------------
# FAILURE CASES
# ---------------------------------------------------------------------------

class TestFormatFailure:
    """Tests pour les échecs."""
    
    def test_failure(self, basic_args):
        """Un échec produit une erreur."""
        result_obj = MockToolResult(
            success=False,
            error="operation failed",
        )
        
        result = format_ast_result(result_obj, basic_args)
        data = json.loads(result)
        
        assert data["success"] is False
        assert data["error"] == "operation failed"


# ---------------------------------------------------------------------------
# SUCCESS CASES - EACH OPERATION
# ---------------------------------------------------------------------------

class TestFormatSuccessOperations:
    """Tests pour chaque opération."""
    
    def test_extract_functions(self):
        """Formatte extract_functions."""
        args = _extract_args_or_fail({
            "path": "hello.py",
            "operation": "extract_functions",
        })
        
        output = [
            {"name": "greet", "line_start": 1},
            {"name": "main", "line_start": 5},
        ]
        result_obj = MockToolResult(success=True, output=output)
        
        result = format_ast_result(result_obj, args)
        data = json.loads(result)
        
        assert data["success"] is True
        assert "greet" in data["formatted"]
        assert "main" in data["formatted"]
    
    def test_find_symbol(self):
        """Formatte find_symbol."""
        args = _extract_args_or_fail({
            "path": "hello.py",
            "operation": "find_symbol",
        })
        
        output = {
            "symbol": "greet",
            "file": "hello.py",
            "line": 1,
        }
        result_obj = MockToolResult(success=True, output=output)
        
        result = format_ast_result(result_obj, args)
        data = json.loads(result)
        
        assert data["success"] is True
        assert "greet" in data["formatted"]
    
    def test_code_mapper(self):
        """Formatte code_mapper."""
        args = _extract_args_or_fail({
            "path": ".",
            "operation": "code_mapper",
        })
        
        output = [
            {"file": "hello.py", "type": "file"},
        ]
        result_obj = MockToolResult(success=True, output=output)
        
        result = format_ast_result(result_obj, args)
        data = json.loads(result)
        
        assert data["success"] is True
        assert "hello.py" in data["formatted"]
    
    def test_rename_symbol(self):
        """Formatte rename_symbol."""
        args = _extract_args_or_fail({
            "path": "hello.py",
            "operation": "rename_symbol",
            "target": {"symbol": "greet", "new_name": "say_hello"},
        })
        
        result_obj = MockToolResult(
            success=True,
            output={"modified": True},
        )
        
        result = format_ast_result(result_obj, args)
        data = json.loads(result)
        
        assert data["success"] is True
        assert "greet" in data["formatted"]
        assert "say_hello" in data["formatted"]
    
    def test_replace_body(self):
        """Formatte replace_body."""
        args = _extract_args_or_fail({
            "path": "hello.py",
            "operation": "replace_body",
        })
        
        result_obj = MockToolResult(
            success=True,
            output={"modified": True},
        )
        
        result = format_ast_result(result_obj, args)
        data = json.loads(result)
        
        assert data["success"] is True
        assert "body replaced" in data["formatted"]
    
    def test_unknown_operation(self):
        """Opération inconnue → format générique."""
        args = _extract_args_or_fail({
            "path": "hello.py",
            "operation": "unknown_op",
        })
        
        result_obj = MockToolResult(success=True, output={})
        
        result = format_ast_result(result_obj, args)
        data = json.loads(result)
        
        assert data["success"] is True