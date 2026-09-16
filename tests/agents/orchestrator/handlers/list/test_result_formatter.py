# tests/agents/orchestrator/handlers/list/test_result_formatter.py

"""
Tests unitaires pour result_formatter.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from typing import Any

import pytest

from agents.orchestrator.handlers.list.result_formatter import (
    format_list_result,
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
# EXCEPTION CASES
# ---------------------------------------------------------------------------

class TestFormatException:
    """Tests pour les exceptions."""
    
    def test_exception_returns_error(self):
        """Une exception produit un JSON d'erreur."""
        exc = RuntimeError("boom")
        
        result = format_list_result(exc, ".")
        data = json.loads(result)
        
        assert data["error"] == "boom"
        assert data["path"] == "."


# ---------------------------------------------------------------------------
# LEGACY CASES
# ---------------------------------------------------------------------------

class TestFormatLegacy:
    """Tests pour les résultats legacy."""
    
    def test_legacy_result(self):
        """Un résultat sans 'success' est considéré comme un succès."""
        legacy = ["a.py", "b.py"]
        
        result = format_list_result(legacy, ".")
        data = json.loads(result)
        
        assert data["success"] is True
        assert data["files"] == ["a.py", "b.py"]


# ---------------------------------------------------------------------------
# FAILURE CASES
# ---------------------------------------------------------------------------

class TestFormatFailure:
    """Tests pour les échecs."""
    
    def test_failed_result(self):
        """Un résultat avec success=False produit une erreur."""
        result_obj = MockToolResult(
            success=False,
            error="permission denied",
        )
        
        result = format_list_result(result_obj, ".")
        data = json.loads(result)
        
        assert data["success"] is False
        assert data["error"] == "permission denied"


# ---------------------------------------------------------------------------
# SUCCESS CASES
# ---------------------------------------------------------------------------

class TestFormatSuccess:
    """Tests pour les succès."""
    
    def test_empty_list(self):
        """Une liste vide formate correctement."""
        result_obj = MockToolResult(success=True, output=[])
        
        result = format_list_result(result_obj, ".")
        data = json.loads(result)
        
        assert data["success"] is True
        assert data["count"] == 0
        assert data["files"] == []
    
    def test_file_list(self):
        """Une liste de fichiers formate correctement."""
        files = ["a.py", "b.py", "c.py"]
        result_obj = MockToolResult(success=True, output=files)
        
        result = format_list_result(result_obj, ".")
        data = json.loads(result)
        
        assert data["success"] is True
        assert data["count"] == 3
        assert "📄 a.py" in data["formatted"]
        assert "📄 b.py" in data["formatted"]
        assert "📄 c.py" in data["formatted"]
    
    def test_non_list_output(self):
        """Un output non-liste formate correctement."""
        result_obj = MockToolResult(
            success=True,
            output={"key": "value"},
        )
        
        result = format_list_result(result_obj, ".")
        data = json.loads(result)
        
        assert data["success"] is True
        assert data["files"] == {"key": "value"}