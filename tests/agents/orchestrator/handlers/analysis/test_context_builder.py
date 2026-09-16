# tests/agents/orchestrator/handlers/analysis/test_context_builder.py

"""
Tests unitaires pour context_builder.
"""

from __future__ import annotations

from typing import cast
from unittest.mock import MagicMock

import pytest

from agents.core.base_agent import AgentContext
from agents.orchestrator.handlers.analysis.context_builder import (
    build_analysis_context,
)


# ---------------------------------------------------------------------------
# FIXTURES
# ---------------------------------------------------------------------------

@pytest.fixture
def ctx():
    """Contexte mocké avec user_input."""
    ctx = MagicMock()
    ctx.user_input = "original request"
    ctx.metadata = {}
    return ctx


# ---------------------------------------------------------------------------
# SUCCESS CASES
# ---------------------------------------------------------------------------

class TestBuildAnalysisContext:
    """Tests pour build_analysis_context."""
    
    def test_prepares_metadata(self, ctx):
        """Prépare les métadonnées."""
        step = {"type": "analysis"}
        content = "hello"
        
        build_analysis_context(ctx, step, content)
        
        assert "analysis_step" in ctx.metadata
        assert ctx.metadata["analysis_step"]["content"] == "hello"
        assert ctx.metadata["analysis_input"] == "hello"
    
    def test_replaces_user_input(self, ctx):
        """Remplace user_input par le contenu."""
        step = {"type": "analysis"}
        content = "hello"
        
        build_analysis_context(ctx, step, content)
        
        assert ctx.user_input == "hello"
    
    def test_restore_recovers_original(self, ctx):
        """restore() récupère le user_input original."""
        step = {"type": "analysis"}
        content = "hello"
        
        analysis_ctx = build_analysis_context(ctx, step, content)
        analysis_ctx.restore()
        
        assert ctx.user_input == "original request"


# ---------------------------------------------------------------------------
# ERROR CASES
# ---------------------------------------------------------------------------

class TestContextBuilderErrors:
    """Tests d'erreur."""
    
    def test_none_ctx(self):
        """
        Rejette None.
        
        Ce test vérifie que build_analysis_context() lève une
        RuntimeError quand ctx est None. Le type est incorrect
        volontairement pour tester le cas d'erreur.
        """
        with pytest.raises(RuntimeError):
            # Pylance: ignore car on teste un cas invalide
            build_analysis_context(None, {}, "hello")  # type: ignore[arg-type]