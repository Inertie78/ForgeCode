# tests/agents/orchestrator/handlers/finish/test_handler.py

"""
Tests d'intégration pour handle_finish.
"""

from __future__ import annotations

from unittest.mock import MagicMock

import pytest

from forgecode.agents.orchestrator.handlers.finish import handle_finish


# ---------------------------------------------------------------------------
# FIXTURES
# ---------------------------------------------------------------------------

@pytest.fixture
def mock_orch():
    return MagicMock()


@pytest.fixture
def ctx():
    return MagicMock()


# ---------------------------------------------------------------------------
# SUCCESS CASES
# ---------------------------------------------------------------------------

class TestHandleFinishSuccess:
    """Tests de succès."""

    @pytest.mark.asyncio
    async def test_default_output(self, mock_orch, ctx):
        """Retourne '' par défaut (le résumé est construit par le chat mode)."""
        step = {}
        meta = {}

        result = await handle_finish(mock_orch, ctx, step, meta)

        assert result == ""
        assert "timeline" in meta
        assert "[Finish] Plan finished" in meta["timeline"]

    @pytest.mark.asyncio
    async def test_custom_output(self, mock_orch, ctx):
        """Retourne le message personnalisé."""
        step = {"output": "Finished!"}
        meta = {}

        result = await handle_finish(mock_orch, ctx, step, meta)

        assert result == "Finished!"

    @pytest.mark.asyncio
    async def test_updates_timeline(self, mock_orch, ctx):
        """Met à jour la timeline."""
        step = {}
        meta = {}

        await handle_finish(mock_orch, ctx, step, meta)

        assert "timeline" in meta
        assert any("Finish" in t for t in meta["timeline"])
