# tests/agents/specialized/debugger/detection/test_detector.py

from dataclasses import dataclass, field
from typing import Any

from forgecode.agents.specialized.debugger.detection.detector import (
    is_patch_related_operation,
)


@dataclass
class FakeCtx:
    metadata: dict[str, Any] = field(default_factory=dict)
    last_result: Any = ""
    user_input: str = ""


class TestDetectorCombined:
    def test_blocking_takes_precedence(self):
        """Même avec des signaux patch, si blocking → False."""
        ctx = FakeCtx(
            metadata={"reviewer_verdict": {"approve": False}},
            last_result="patch pipeline",
        )
        assert is_patch_related_operation(ctx) is False

    def test_patch_signal_no_blocking(self):
        ctx = FakeCtx(last_result="patch pipeline")
        assert is_patch_related_operation(ctx) is True

    def test_no_signal(self):
        ctx = FakeCtx()
        assert is_patch_related_operation(ctx) is False

    def test_ast_error_with_patch_signal(self):
        ctx = FakeCtx(
            metadata={"error_type": "invalid_ast"},
            last_result="patch",
        )
        assert is_patch_related_operation(ctx) is False
