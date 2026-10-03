# tests/agents/specialized/reviewer/test_auto_approve.py

from forgecode.agents.specialized.reviewer.auto_approve import should_auto_approve

from .conftest import FakeCtx


class TestFromResult:
    def test_patch_accepted(self):
        ctx = FakeCtx(last_result="PATCH ACCEPTED")
        assert should_auto_approve(ctx) is True

    def test_project_tool(self):
        ctx = FakeCtx(last_result='{"output": {"total_files": 5}}')
        assert should_auto_approve(ctx) is True


class TestFromStepType:
    def test_read_step(self):
        ctx = FakeCtx(last_step={"type": "read", "tool": ""})
        assert should_auto_approve(ctx) is True

    def test_analysis_step(self):
        ctx = FakeCtx(last_step={"type": "analysis", "tool": ""})
        assert should_auto_approve(ctx) is True


class TestFromTool:
    def test_read_file_tool(self):
        ctx = FakeCtx(last_step={"type": "unknown", "tool": "read_file"})
        assert should_auto_approve(ctx) is True


class TestNoAutoApprove:
    def test_unknown(self):
        ctx = FakeCtx(
            last_step={"type": "unknown", "tool": "unknown_tool"},
            last_result="",
        )
        assert should_auto_approve(ctx) is False
