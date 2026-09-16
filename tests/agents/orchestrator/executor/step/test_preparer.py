# tests/agents/orchestrator/executor/step/test_preparer.py

"""Tests pour step/preparer.py."""

from __future__ import annotations

from unittest.mock import MagicMock

import pytest

from agents.orchestrator.executor.step.preparer import (
    prepare_step,
)


class TestPrepareStep:
    def test_extracts_type_and_tool(self):
        exec_ctx = MagicMock()
        exec_ctx.meta = {"timeline": [], "tools_used": []}
        
        step = {"type": "read", "tool": "read_file"}
        step_type, tool_name = prepare_step(step, exec_ctx)
        
        assert step_type == "read"
        assert tool_name == "read_file"
    
    def test_missing_type(self):
        exec_ctx = MagicMock()
        exec_ctx.meta = {"timeline": [], "tools_used": []}
        
        step_type, tool_name = prepare_step({}, exec_ctx)
        
        assert step_type == "unknown"
        assert tool_name is None
    
    def test_timeline_updated(self):
        exec_ctx = MagicMock()
        exec_ctx.meta = {"timeline": [], "tools_used": []}
        
        prepare_step({"type": "read", "tool": "read_file"}, exec_ctx)
        
        assert len(exec_ctx.meta["timeline"]) == 1
        assert "[Step] read" in exec_ctx.meta["timeline"][0]
    
    def test_tool_recorded(self):
        exec_ctx = MagicMock()
        exec_ctx.meta = {"timeline": [], "tools_used": []}
        
        prepare_step({"type": "read", "tool": "read_file"}, exec_ctx)
        
        assert "read_file" in exec_ctx.meta["tools_used"]
        assert exec_ctx.meta["last_tool"] == "read_file"
    
    def test_tool_not_duplicated(self):
        exec_ctx = MagicMock()
        exec_ctx.meta = {"timeline": [], "tools_used": ["read_file"]}
        
        prepare_step({"type": "read", "tool": "read_file"}, exec_ctx)
        
        assert exec_ctx.meta["tools_used"].count("read_file") == 1