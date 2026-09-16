# tests/agents/orchestrator/executor/verification/test_files_checker.py

"""Tests pour verification/files_checker.py."""

from __future__ import annotations

from pathlib import Path
from unittest.mock import MagicMock

import pytest

from agents.orchestrator.executor.verification.files_checker import (
    verify_fix_files,
)


class TestVerifyFixFiles:
    @pytest.mark.asyncio
    async def test_files_exist(self, tmp_path: Path):
        (tmp_path / "a.py").write_text("x = 1\n")
        
        ctx = MagicMock()
        ctx.workspace_root = str(tmp_path)
        
        assert await verify_fix_files(ctx) is True
    
    @pytest.mark.asyncio
    async def test_no_files(self, tmp_path: Path):
        ctx = MagicMock()
        ctx.workspace_root = str(tmp_path)
        
        assert await verify_fix_files(ctx) is False
    
    @pytest.mark.asyncio
    async def test_only_non_python(self, tmp_path: Path):
        (tmp_path / "readme.txt").write_text("x")
        
        ctx = MagicMock()
        ctx.workspace_root = str(tmp_path)
        
        assert await verify_fix_files(ctx) is False