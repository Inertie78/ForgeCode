# tests/agents/orchestrator/handlers/review/test_context_preparer.py

"""
Tests unitaires pour context_preparer.
"""

from __future__ import annotations

from unittest.mock import MagicMock

from agents.orchestrator.handlers.review.context_preparer import (
    prepare_review_context,
)


# ---------------------------------------------------------------------------
# SUCCESS CASES
# ---------------------------------------------------------------------------

class TestPrepareReviewContext:
    """Tests pour prepare_review_context."""
    
    def test_copies_patch_and_diff(self):
        """Copie last_patch → patch et patch_diff → diff."""
        ctx = MagicMock()
        ctx.metadata = {
            "last_patch": "patch content",
            "patch_diff": "diff content",
        }
        
        prepare_review_context(ctx)
        
        assert ctx.metadata["patch"] == "patch content"
        assert ctx.metadata["diff"] == "diff content"
    
    def test_defaults_when_missing(self):
        """Utilise des defaults si absent."""
        ctx = MagicMock()
        ctx.metadata = {}
        
        prepare_review_context(ctx)
        
        assert ctx.metadata["patch"] == ""
        assert ctx.metadata["diff"] == ""


# ---------------------------------------------------------------------------
# EDGE CASES
# ---------------------------------------------------------------------------

class TestPrepareReviewContextEdgeCases:
    """Tests de cas limites."""
    
    def test_none_ctx(self):
        """Ne crash pas avec None."""
        prepare_review_context(None)
    
    def test_ctx_without_metadata(self):
        """Ne crash pas sans attribut metadata."""
        ctx = MagicMock(spec=[])
        prepare_review_context(ctx)