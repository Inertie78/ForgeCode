# tests/agents/orchestrator/handlers/patch/test_handler.py

"""
Tests d'intégration pour handle_patch.
"""

from __future__ import annotations

import json
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from agents.orchestrator.handlers.patch import handle_patch


# ---------------------------------------------------------------------------
# FIXTURES
# ---------------------------------------------------------------------------

@pytest.fixture
def mock_orch():
    """Orchestrateur avec pipeline mocké."""
    orch = MagicMock()
    orch.agents = {"reviewer_strict": MagicMock()}
    orch.tools = MagicMock()
    orch.min_score = 80
    
    # ✅ Fonction async qui ATTEND la coroutine
    async def run_controlled(coro):
        try:
            await coro
        except Exception:
            pass
        
        return (
            {"success": True},
            {
                "patches": [{"diff": "..."}],
                "reviews": [],
                "timeline": [],
                "patch_diff": "diff content",
            },
        )
    
    orch.run_controlled = run_controlled
    
    return orch


@pytest.fixture
def ctx():
    """Contexte mocké."""
    ctx = MagicMock()
    ctx.metadata = {}
    return ctx


@pytest.fixture
def backup_manager():
    """Backup manager mocké."""
    return MagicMock()


# ---------------------------------------------------------------------------
# AUTO-MOCK PATCHPIPELINE.RUN (LOCAL)
# ---------------------------------------------------------------------------

@pytest.fixture(autouse=True)
def _mock_pipeline_run():
    """
    Mock PatchPipeline.run pour que la coroutine soit
    toujours attendue (évite le warning).
    """
    with patch(
        "agents.orchestrator.patch_pipeline.PatchPipeline.run",
        new_callable=AsyncMock,
        return_value=(
            {"success": True},
            {
                "patches": [{"diff": "..."}],
                "reviews": [],
                "timeline": [],
                "patch_diff": "diff content",
            },
        ),
    ):
        yield


# ---------------------------------------------------------------------------
# SUCCESS CASES
# ---------------------------------------------------------------------------

class TestHandlePatchSuccess:
    """Tests de succès."""
    
    @pytest.mark.asyncio
    async def test_valid_args(
        self,
        mock_orch,
        ctx,
        backup_manager,
    ):
        """Accepte des args valides."""
        step = {
            "path": "hello.py",
            "instructions": "Change to f-string",
        }
        meta = {}
        
        result = await handle_patch(
            mock_orch,
            ctx,
            step,
            meta,
            backup_manager,
        )
        
        data = json.loads(result)
        assert data["success"] is True
    
    @pytest.mark.asyncio
    async def test_updates_meta(
        self,
        mock_orch,
        ctx,
        backup_manager,
    ):
        """Met à jour meta."""
        step = {
            "path": "hello.py",
            "instructions": "Change",
        }
        meta = {}
        
        await handle_patch(
            mock_orch,
            ctx,
            step,
            meta,
            backup_manager,
        )
        
        assert "patches" in meta
        assert "timeline" in meta


# ---------------------------------------------------------------------------
# ERROR CASES
# ---------------------------------------------------------------------------

class TestHandlePatchErrors:
    """Tests d'erreur."""
    
    @pytest.mark.asyncio
    async def test_missing_path(
        self,
        mock_orch,
        ctx,
        backup_manager,
    ):
        """Rejette si path manquant."""
        step = {"instructions": "test"}
        meta = {"timeline": []}
        
        result = await handle_patch(
            mock_orch,
            ctx,
            step,
            meta,
            backup_manager,
        )
        
        data = json.loads(result)
        assert "error" in data
    
    @pytest.mark.asyncio
    async def test_missing_instructions(
        self,
        mock_orch,
        ctx,
        backup_manager,
    ):
        """Rejette si instructions manquantes."""
        step = {"path": "hello.py"}
        meta = {"timeline": []}
        
        result = await handle_patch(
            mock_orch,
            ctx,
            step,
            meta,
            backup_manager,
        )
        
        data = json.loads(result)
        assert "error" in data