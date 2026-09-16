# tests/agents/specialized/planner/validators/test_execute.py

"""Tests pour validators/execute.py."""

from __future__ import annotations

import pytest

from agents.specialized.planner.validators.execute import (
    validate_execute,
)
from agents.specialized.planner.constants import (
    DEFAULT_NO_COMMAND,
    DEFAULT_TIMEOUT,
    DEFAULT_MAX_OUTPUT,
)


class TestBasicValidation:
    def test_normal_command(self):
        step = {"command": "pytest"}
        result = validate_execute(step)
        
        assert result["type"] == "execute"
        assert result["tool"] == "run_command"
        assert result["command"] == "pytest"
        assert result["timeout"] == DEFAULT_TIMEOUT
        assert result["max_output"] == DEFAULT_MAX_OUTPUT


class TestCommandExtraction:
    def test_content_fallback(self):
        step = {"content": "pytest"}
        result = validate_execute(step)
        
        assert result["command"] == "pytest"
    
    def test_empty_command_uses_default(self):
        step = {}
        result = validate_execute(step)
        
        assert result["command"] == DEFAULT_NO_COMMAND


class TestCustomOptions:
    def test_timeout(self):
        step = {"command": "x", "timeout": 60}
        result = validate_execute(step)
        
        assert result["timeout"] == 60
    
    def test_max_output(self):
        step = {"command": "x", "max_output": 1000}
        result = validate_execute(step)
        
        assert result["max_output"] == 1000