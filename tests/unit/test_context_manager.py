# tests/unit/test_context_manager.py

"""
Tests unitaires pour ContextManager.
"""

from __future__ import annotations

import pytest

from core.context.context_manager import ContextManager


# ---------------------------------------------------------------------------
# BASIC LOADING
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_loads_single_file(tmp_path):
    """Charge un fichier basique."""
    (tmp_path / "a.py").write_text("hello world")
    
    cm = ContextManager(str(tmp_path), max_tokens=50)
    ctx = await cm.build_context("a")
    
    assert len(ctx) == 1
    assert ctx[0]["path"].endswith("a.py")


# ---------------------------------------------------------------------------
# CONTENT MATCHING
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_loads_matching_files(tmp_path):
    """Charge les fichiers correspondant à la requête."""
    file = tmp_path / "a.py"
    file.write_text("print('hello')")
    
    cm = ContextManager(str(tmp_path), max_tokens=200)
    ctx = await cm.build_context("a")
    
    assert ctx
    assert any("a.py" in f["path"] for f in ctx)