# tests/agents/orchestrator/patch_pipeline/test_generator_generator.py

from pathlib import Path

import pytest

from forgecode.agents.orchestrator.patch_pipeline import meta as meta_utils
from forgecode.agents.orchestrator.patch_pipeline.generator.generator import (
    generate_patch,
)

from .conftest import FakeTool, FakeToolResult


@pytest.mark.asyncio
class TestGeneratePatchHappyPath:
    async def test_basic_success(self, workspace: Path):
        patch = "--- target.py\n+++ target.py\n@@\n-a\n+b\n"
        gen_tool = FakeTool(result=FakeToolResult(
            success=True,
            metadata={
                "patch": patch,
                "source_hash": "src",
                "target_hash": "tgt",
            },
        ))
        meta = meta_utils.new_meta()
        args = {"path": "target.py"}

        result = await generate_patch(gen_tool, args, meta, workspace)

        assert result == patch
        assert meta["source_hash"] == "src"
        assert meta["target_hash"] == "tgt"
        assert "Patch generated" in meta["timeline"]


@pytest.mark.asyncio
class TestGeneratePatchErrors:
    async def test_tool_raises_exception(self, workspace: Path):
        gen_tool = FakeTool(exception=RuntimeError("crash"))
        meta = meta_utils.new_meta()

        result = await generate_patch(gen_tool, {}, meta, workspace)
        assert result is None
        assert "Patch generation error" in meta["timeline"]

    async def test_success_false(self, workspace: Path):
        gen_tool = FakeTool(result=FakeToolResult(
            success=False,
            error="Tool failed",
        ))
        meta = meta_utils.new_meta()

        result = await generate_patch(gen_tool, {}, meta, workspace)
        assert result is None
        assert meta["last_error"] == "Tool failed"

    async def test_empty_patch(self, workspace: Path):
        gen_tool = FakeTool(result=FakeToolResult(
            success=True,
            metadata={"patch": "   ", "source_hash": "s", "target_hash": "t"},
        ))
        meta = meta_utils.new_meta()

        result = await generate_patch(gen_tool, {}, meta, workspace)
        assert result is None
        assert "No patch generated" in meta["timeline"]

    async def test_missing_source_hash(self, workspace: Path):
        gen_tool = FakeTool(result=FakeToolResult(
            success=True,
            metadata={
                "patch": "--- a\n+++ a\n",
                "target_hash": "t",
            },
        ))
        meta = meta_utils.new_meta()

        result = await generate_patch(gen_tool, {}, meta, workspace)
        assert result is None
        assert "Source hash missing" in meta["timeline"]

    async def test_missing_target_hash(self, workspace: Path):
        gen_tool = FakeTool(result=FakeToolResult(
            success=True,
            metadata={
                "patch": "--- a\n+++ a\n",
                "source_hash": "s",
            },
        ))
        meta = meta_utils.new_meta()

        result = await generate_patch(gen_tool, {}, meta, workspace)
        assert result is None
        assert "Target hash missing" in meta["timeline"]

    async def test_path_escape_fails(self, workspace: Path):
        # patch qui sort du workspace
        outside = Path("/etc/passwd")
        patch = f"--- {outside}\n+++ {outside}\n"
        gen_tool = FakeTool(result=FakeToolResult(
            success=True,
            metadata={
                "patch": patch,
                "source_hash": "s",
                "target_hash": "t",
            },
        ))
        meta = meta_utils.new_meta()

        result = await generate_patch(gen_tool, {}, meta, workspace)
        assert result is None
        assert "Patch path validation failed" in meta["timeline"]


@pytest.mark.asyncio
class TestGeneratePatchSanitization:
    async def test_strips_language_line(self, workspace: Path):
        patch = "python\n--- target.py\n+++ target.py\n"
        gen_tool = FakeTool(result=FakeToolResult(
            success=True,
            metadata={
                "patch": patch,
                "source_hash": "s",
                "target_hash": "t",
            },
        ))
        meta = meta_utils.new_meta()

        result = await generate_patch(gen_tool, {}, meta, workspace)
        assert result is not None
        assert not result.startswith("python")
