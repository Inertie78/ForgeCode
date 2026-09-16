# tests/agents/specialized/planner/validators/test_control.py

"""Tests pour validators/control.py."""

from __future__ import annotations

import pytest

from agents.specialized.planner.validators.control import (
    validate_control_step,
)


class TestControlSteps:
    @pytest.mark.parametrize("step_type", ["review", "test", "finish"])
    def test_valid_types(self, step_type):
        step = {"type": step_type}
        result = validate_control_step(step)
        
        assert result == {"type": step_type}
    
    def test_strips_other_keys(self):
        step = {"type": "review", "extra": "value", "another": 42}
        result = validate_control_step(step)
        
        assert result == {"type": "review"}