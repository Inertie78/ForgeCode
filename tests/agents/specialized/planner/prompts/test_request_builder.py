# tests/agents/specialized/planner/prompts/test_request_builder.py

"""Tests pour prompts/request_builder.py."""

from __future__ import annotations

import pytest

from forgecode.agents.specialized.planner.prompts.request_builder import (
    build_request,
)
from forgecode.models.core.base import LLMConfig


class TestBuildRequest:
    def test_basic(self):
        config = LLMConfig(
            model_name="test",
            temperature=0.0,
            max_tokens=100,
            top_p=1.0,
        )
        result = build_request("System", "User", config)

        assert result.system_prompt == "System"
        assert len(result.messages) == 1
        assert result.messages[0]["role"] == "user"
        assert result.messages[0]["content"] == "User"
        assert result.config is config
