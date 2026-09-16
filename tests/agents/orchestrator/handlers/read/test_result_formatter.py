# tests/agents/orchestrator/handlers/read/test_result_formatter.py

"""
Tests unitaires pour result_formatter.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from typing import Any

import pytest

from agents.orchestrator.handlers.read.result_formatter import (
    format_read_result,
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
        
        result = format_read_result(exc, "hello.py")
        data = json.loads(result)
        
        assert data["error"] == "boom"
        assert data["path"] == "hello.py"


# ---------------------------------------------------------------------------
# LEGACY CASES
# ---------------------------------------------------------------------------

class TestFormatLegacy:
    """Tests pour les résultats legacy."""
    
    def test_legacy_result(self):
        """Un résultat sans 'success' est considéré comme un succès."""
        legacy = "file content"
        
        result = format_read_result(legacy, "hello.py")
        data = json.loads(result)
        
        assert data["success"] is True
        assert data["content"] == "file content"
        assert data["path"] == "hello.py"


# ---------------------------------------------------------------------------
# STANDARD CASES
# ---------------------------------------------------------------------------

class TestFormatStandard:
    """Tests pour les ToolResult standards."""
    
    def test_success(self):
        """Un succès formate correctement."""
        result_obj = MockToolResult(
            success=True,
            output="content",
        )
        
        result = format_read_result(result_obj, "hello.py")
        data = json.loads(result)
        
        assert data["success"] is True
        assert data["content"] == "content"
    
    def test_failure(self):
        """Un échec formate correctement."""
        result_obj = MockToolResult(
            success=False,
            error="file not found",
        )
        
        result = format_read_result(result_obj, "hello.py")
        data = json.loads(result)
        
        assert data["success"] is False
        assert data["error"] == "file not found"