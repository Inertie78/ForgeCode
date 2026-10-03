# tests/agents/specialized/debugger/detection/test_guards.py

from dataclasses import dataclass, field
from typing import Any

from forgecode.agents.specialized.debugger.detection.guards import (
    check_blocking_signals,
)


@dataclass
class FakeCtx:
    metadata: dict[str, Any] = field(default_factory=dict)
    last_result: Any = ""


class TestNoBlocking:
    def test_empty_ctx(self):
        assert check_blocking_signals(FakeCtx()) is False


class TestReviewerVerdictBlocks:
    def test_approve_false(self):
        ctx = FakeCtx(metadata={
            "reviewer_verdict": {"approve": False},
        })
        assert check_blocking_signals(ctx) is True

    def test_verdict_reject(self):
        ctx = FakeCtx(metadata={
            "reviewer_verdict": {"verdict": "reject"},
        })
        assert check_blocking_signals(ctx) is True

    def test_approve_true_does_not_block(self):
        ctx = FakeCtx(metadata={
            "reviewer_verdict": {"approve": True},
        })
        assert check_blocking_signals(ctx) is False


class TestAstErrorBlocks:
    def test_error_type_invalid_ast(self):
        ctx = FakeCtx(metadata={"error_type": "invalid_ast"})
        assert check_blocking_signals(ctx) is True

    def test_last_error_contains_ast(self):
        ctx = FakeCtx(metadata={"last_error": "AST error"})
        assert check_blocking_signals(ctx) is True

    def test_last_error_contains_invalid_ast(self):
        ctx = FakeCtx(metadata={"last_error": "got invalid_ast here"})
        assert check_blocking_signals(ctx) is True

    def test_other_error_does_not_block(self):
        ctx = FakeCtx(metadata={"last_error": "some other error"})
        assert check_blocking_signals(ctx) is False


class TestLastResultBlocks:
    def test_error_type_invalid_ast(self):
        ctx = FakeCtx(last_result='{"error_type": "invalid_ast"}')
        assert check_blocking_signals(ctx) is True

    def test_error_contains_ast(self):
        ctx = FakeCtx(last_result='{"error": "AST parse failed"}')
        assert check_blocking_signals(ctx) is True

    def test_approve_false_in_last_result(self):
        ctx = FakeCtx(last_result='{"approve": false}')
        assert check_blocking_signals(ctx) is True

    def test_invalid_json_does_not_block(self):
        ctx = FakeCtx(last_result="not json")
        assert check_blocking_signals(ctx) is False
