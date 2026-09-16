# tests/agents/orchestrator/executor/step/test_validator.py

"""Tests pour step/validator.py."""

from __future__ import annotations

from unittest.mock import MagicMock

import pytest

from agents.orchestrator.executor.step.validator import (
    validate_step,
)


class TestValidStep:
    def test_dict_step(self):
        exec_ctx = MagicMock()
        exec_ctx.meta = {}
        
        result = validate_step({"type": "read"}, exec_ctx)
        
        assert result is None


class TestInvalidStep:
    @pytest.mark.parametrize("step", [None, "string", 42, [], ()])
    def test_not_dict(self, step):
        exec_ctx = MagicMock()
        exec_ctx.meta = {"timeline": []}
        
        result = validate_step(step, exec_ctx)
        
        assert result is not None
        assert result[0]["success"] is False
        assert result[0]["error_type"] == "invalid_step"
    
    def test_timeline_updated(self):
        exec_ctx = MagicMock()
        exec_ctx.meta = {"timeline": [], "errors_detected": 0}
        
        validate_step(None, exec_ctx)
        
        assert len(exec_ctx.meta["timeline"]) == 1
        assert exec_ctx.meta["errors_detected"] == 1