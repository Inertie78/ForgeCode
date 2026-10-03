# tests/agents/specialized/debugger/detection/test_signals.py

from dataclasses import dataclass, field
from typing import Any

from forgecode.agents.specialized.debugger.detection.signals import (
    detect_patch_signals,
)


@dataclass
class FakeCtx:
    metadata: dict[str, Any] = field(default_factory=dict)
    last_result: Any = ""
    user_input: str = ""


class TestLastResultSignal:
    def test_contains_patch(self):
        ctx = FakeCtx(last_result="applying patch...")
        assert detect_patch_signals(ctx) is True

    def test_contains_patch_pipeline(self):
        ctx = FakeCtx(last_result="Patch Pipeline running")
        assert detect_patch_signals(ctx) is True

    def test_no_patch(self):
        ctx = FakeCtx(last_result="just running tests")
        assert detect_patch_signals(ctx) is False


class TestUserInputSignal:
    def test_contains_patch(self):
        ctx = FakeCtx(user_input="please patch this file")
        assert detect_patch_signals(ctx) is True

    def test_contains_generate_patch(self):
        ctx = FakeCtx(user_input="generate patch for me")
        assert detect_patch_signals(ctx) is True

    def test_contains_apply_patch(self):
        ctx = FakeCtx(user_input="apply patch")
        assert detect_patch_signals(ctx) is True

    def test_no_patch(self):
        ctx = FakeCtx(user_input="write a function")
        assert detect_patch_signals(ctx) is False


class TestMetadataToolsSignal:
    def test_tools_used_contains_generate_patch(self):
        ctx = FakeCtx(metadata={
            "tools_used": ["generate_patch_from_instructions"],
        })
        assert detect_patch_signals(ctx) is True

    def test_tools_used_contains_apply_patch(self):
        ctx = FakeCtx(metadata={"tools_used": ["apply_patch"]})
        assert detect_patch_signals(ctx) is True

    def test_last_tool(self):
        ctx = FakeCtx(metadata={"last_tool": "apply_patch"})
        assert detect_patch_signals(ctx) is True

    def test_last_patch_key(self):
        ctx = FakeCtx(metadata={"last_patch": "something"})
        assert detect_patch_signals(ctx) is True

    def test_no_signal(self):
        ctx = FakeCtx(metadata={"tools_used": ["read_file"]})
        assert detect_patch_signals(ctx) is False


class TestLastStepSignal:
    def test_last_step_with_patch_tool(self):
        ctx = FakeCtx(metadata={
            "last_step": {"tool": "apply_patch"},
        })
        assert detect_patch_signals(ctx) is True

    def test_last_step_other_tool(self):
        ctx = FakeCtx(metadata={
            "last_step": {"tool": "read_file"},
        })
        assert detect_patch_signals(ctx) is False
