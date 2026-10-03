# tests/agents/orchestrator/patch_pipeline/test_pipeline.py

from pathlib import Path
from typing import Any, cast

import pytest

from forgecode.agents.orchestrator.patch_pipeline import PatchPipeline
from forgecode.agents.orchestrator.patch_pipeline.constants import (
    APPLY_TOOL_NAME,
    GENERATE_TOOL_NAME,
)
from forgecode.agents.orchestrator.patch_pipeline.hasher import hash_file

from .conftest import (
    FakeApplyTool,
    FakeBackupManager,
    FakeContext,
    FakeOrchestrator,
    FakeReviewer,
    FakeTool,
    FakeToolResult,
)


def _make_ctx(
    workspace: Path,
    orchestrator: Any = None,
) -> Any:
    """Retourne un FakeContext typé Any pour Pylance."""
    return FakeContext(workspace_root=workspace, orchestrator=orchestrator)


def _make_success_tool(workspace: Path, target_name: str, new_content: str):
    target = workspace / target_name
    source_hash = hash_file(target)

    target.write_text(new_content)
    target_hash = hash_file(target)
    target.write_text("print('hello')\n")

    patch = f"--- {target_name}\n+++ {target_name}\n@@\n-a\n+b\n"

    return FakeTool(result=FakeToolResult(
        success=True,
        metadata={
            "patch": patch,
            "source_hash": source_hash,
            "target_hash": target_hash,
        },
    ))


def _make_pipeline(
    workspace: Path,
    gen_tool: Any,
    apply_tool: Any,
    reviewer: Any,
    backup_manager: Any = None,
) -> PatchPipeline:
    if backup_manager is None:
        backup_manager = FakeBackupManager()

    return PatchPipeline(
        tools={
            GENERATE_TOOL_NAME: gen_tool,
            APPLY_TOOL_NAME: apply_tool,
        },
        reviewer_strict=reviewer,
        min_score=80,
        backup_manager=backup_manager,
    )


@pytest.mark.asyncio
class TestPipelineHappyPath:
    async def test_full_success(self, workspace: Path, orchestrator: Any):
        target_name = "target.py"
        new_content = "print('world')\n"

        gen_tool = _make_success_tool(workspace, target_name, new_content)
        apply_tool = FakeApplyTool(new_content=new_content)
        reviewer = FakeReviewer(review={"score": 95, "verdict": "accept"})

        pipeline = _make_pipeline(workspace, gen_tool, apply_tool, reviewer)
        ctx = _make_ctx(workspace, orchestrator)

        result, meta = await pipeline.run(ctx, target_name, {})

        assert result == "PATCH ACCEPTED"
        assert "Patch accepted" in meta["timeline"]
        assert orchestrator.last_patch is not None
        assert orchestrator.last_patch["path"] == str(
            (workspace / target_name).resolve()
        )


@pytest.mark.asyncio
class TestPipelineRejection:
    async def test_patch_rejected_rolls_back(self, workspace: Path):
        target_name = "target.py"
        new_content = "print('world')\n"

        gen_tool = _make_success_tool(workspace, target_name, new_content)
        apply_tool = FakeApplyTool(new_content=new_content)
        reviewer = FakeReviewer(review={"score": 10, "verdict": "reject"})

        pipeline = _make_pipeline(workspace, gen_tool, apply_tool, reviewer)
        ctx = _make_ctx(workspace)

        result, meta = await pipeline.run(ctx, target_name, {})

        assert result == "REJECTED PATCH"
        assert meta["rollback_success"] is True
        assert (workspace / target_name).read_text() == "print('hello')\n"


@pytest.mark.asyncio
class TestPipelineErrors:
    async def test_invalid_path(self, workspace: Path):
        gen_tool = FakeTool(result=None)
        apply_tool = FakeApplyTool(new_content="x")
        reviewer = FakeReviewer(review={})

        pipeline = _make_pipeline(workspace, gen_tool, apply_tool, reviewer)
        ctx = _make_ctx(workspace)

        result, meta = await pipeline.run(ctx, "../outside.py", {})
        assert "Invalid path" in result

    async def test_target_not_found(self, workspace: Path):
        gen_tool = FakeTool(result=None)
        apply_tool = FakeApplyTool(new_content="x")
        reviewer = FakeReviewer(review={})

        pipeline = _make_pipeline(workspace, gen_tool, apply_tool, reviewer)
        ctx = _make_ctx(workspace)

        result, meta = await pipeline.run(ctx, "nonexistent.py", {})
        assert "Target file not found" in result

    async def test_missing_tool(self, workspace: Path):
        apply_tool = FakeApplyTool(new_content="x")
        reviewer = FakeReviewer(review={})

        pipeline = PatchPipeline(
            tools={APPLY_TOOL_NAME: apply_tool},
            reviewer_strict=reviewer,
            min_score=80,
            backup_manager=FakeBackupManager(),
        )
        ctx = _make_ctx(workspace)

        result, meta = await pipeline.run(ctx, "target.py", {})
        assert "Missing tool" in result

    async def test_backup_fails(self, workspace: Path):
        gen_tool = _make_success_tool(workspace, "target.py", "x\n")
        apply_tool = FakeApplyTool(new_content="x")
        reviewer = FakeReviewer(review={})

        pipeline = _make_pipeline(
            workspace, gen_tool, apply_tool, reviewer,
            backup_manager=FakeBackupManager(fail=True),
        )
        ctx = _make_ctx(workspace)

        result, meta = await pipeline.run(ctx, "target.py", {})
        assert "Backup failed" in result

    async def test_no_patch_generated(self, workspace: Path):
        gen_tool = FakeTool(result=FakeToolResult(
            success=True,
            metadata={"patch": "", "source_hash": "s", "target_hash": "t"},
        ))
        apply_tool = FakeApplyTool(new_content="x")
        reviewer = FakeReviewer(review={})

        pipeline = _make_pipeline(workspace, gen_tool, apply_tool, reviewer)
        ctx = _make_ctx(workspace)

        result, meta = await pipeline.run(ctx, "target.py", {})
        assert "No patch generated" in result

    async def test_review_crashes(self, workspace: Path):
        target_name = "target.py"
        new_content = "print('world')\n"

        gen_tool = _make_success_tool(workspace, target_name, new_content)
        apply_tool = FakeApplyTool(new_content=new_content)
        reviewer = FakeReviewer(exception=RuntimeError("review crash"))

        pipeline = _make_pipeline(workspace, gen_tool, apply_tool, reviewer)
        ctx = _make_ctx(workspace)

        result, meta = await pipeline.run(ctx, target_name, {})
        assert "ReviewStrict failed" in result
        assert meta["rollback_success"] is True


@pytest.mark.asyncio
class TestPipelineContextStorage:
    async def test_stored_in_orchestrator_if_available(
        self, workspace: Path, orchestrator: Any,
    ):
        target_name = "target.py"
        new_content = "print('world')\n"

        gen_tool = _make_success_tool(workspace, target_name, new_content)
        apply_tool = FakeApplyTool(new_content=new_content)
        reviewer = FakeReviewer(review={"score": 95, "verdict": "accept"})

        pipeline = _make_pipeline(workspace, gen_tool, apply_tool, reviewer)
        ctx = _make_ctx(workspace, orchestrator)

        await pipeline.run(ctx, target_name, {})

        assert orchestrator.last_patch is not None

    async def test_fallback_to_context(self, workspace: Path):
        target_name = "target.py"
        new_content = "print('world')\n"

        gen_tool = _make_success_tool(workspace, target_name, new_content)
        apply_tool = FakeApplyTool(new_content=new_content)
        reviewer = FakeReviewer(review={"score": 95, "verdict": "accept"})

        pipeline = _make_pipeline(workspace, gen_tool, apply_tool, reviewer)
        ctx = _make_ctx(workspace, orchestrator=None)

        await pipeline.run(ctx, target_name, {})

        assert ctx.get_last_patch() is not None
