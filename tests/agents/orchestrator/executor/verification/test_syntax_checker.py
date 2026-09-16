# tests/agents/orchestrator/executor/verification/test_syntax_checker.py

"""Tests pour verification/syntax_checker.py."""

from __future__ import annotations

from pathlib import Path
from unittest.mock import MagicMock

import pytest

from agents.orchestrator.executor.verification.syntax_checker import (
    verify_fix_syntax,
)


class TestVerifyFixSyntax:
    @pytest.mark.asyncio
    async def test_valid_syntax(self, tmp_path: Path):
        (tmp_path / "a.py").write_text("x = 1\n")
        
        ctx = MagicMock()
        ctx.workspace_root = str(tmp_path)
        
        assert await verify_fix_syntax(ctx) is True
    
    @pytest.mark.asyncio
    async def test_invalid_syntax(self, tmp_path: Path):
        (tmp_path / "a.py").write_text("def f(:\n")
        
        ctx = MagicMock()
        ctx.workspace_root = str(tmp_path)
        
        assert await verify_fix_syntax(ctx) is False
    
    @pytest.mark.asyncio
    async def test_no_files(self, tmp_path: Path):
        ctx = MagicMock()
        ctx.workspace_root = str(tmp_path)
        
        assert await verify_fix_syntax(ctx) is True
    
    @pytest.mark.asyncio
    async def test_multiple_files_one_invalid(self, tmp_path: Path):
        (tmp_path / "ok.py").write_text("x = 1\n")
        (tmp_path / "bad.py").write_text("def f(:\n")
        
        ctx = MagicMock()
        ctx.workspace_root = str(tmp_path)
        
        assert await verify_fix_syntax(ctx) is False
    
    @pytest.mark.asyncio
    async def test_nonexistent_workspace(self):
        ctx = MagicMock()
        ctx.workspace_root = "/nonexistent/xyz"
        
        assert await verify_fix_syntax(ctx) is True