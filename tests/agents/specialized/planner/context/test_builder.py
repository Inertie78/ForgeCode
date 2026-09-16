# tests/agents/specialized/planner/context/test_builder.py

"""Tests pour context/builder.py."""

from __future__ import annotations

from unittest.mock import AsyncMock, MagicMock

import pytest

from agents.specialized.planner.context.builder import (
    build_context,
    build_context_snippet,
)


class TestBuildContext:
    @pytest.mark.asyncio
    async def test_returns_files_and_paths(self):
        cm = MagicMock()
        cm.build_context = AsyncMock(return_value=[
            {"path": "a.py", "score": 0.95},
            {"path": "b.py", "score": 0.85},
        ])
        
        files, paths = await build_context(cm, "test")
        
        assert len(files) == 2
        assert paths == ["a.py", "b.py"]


class TestBuildContextSnippet:
    def test_empty(self):
        result = build_context_snippet([])
        assert result == ""
    
    def test_single_file(self):
        files = [{"path": "a.py", "score": 0.95}]
        result = build_context_snippet(files)
        
        assert "- a.py (score=0.95)" in result
    
    def test_max_files(self):
        files = [
            {"path": f"f{i}.py", "score": 0.5}
            for i in range(20)
        ]
        result = build_context_snippet(files)
        
        # Seuls les 10 premiers sont inclus
        assert result.count("- f") == 10