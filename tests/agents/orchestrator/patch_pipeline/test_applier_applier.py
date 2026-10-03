# tests/agents/orchestrator/patch_pipeline/test_applier_applier.py

from pathlib import Path

import pytest

from forgecode.agents.orchestrator.patch_pipeline import meta as meta_utils
from forgecode.agents.orchestrator.patch_pipeline.applier.applier import apply_patch
from forgecode.agents.orchestrator.patch_pipeline.hasher import hash_file

from .conftest import FakeApplyTool, FakeContext, FakeToolResult


def _build_meta(workspace: Path, target: Path, new_content: str):
    """Construit un meta cohérent pour un apply réussi."""
    meta = meta_utils.new_meta()
    meta["resolved_path"] = str(target)
    meta["source_hash"] = hash_file(target)
    meta["target_hash"] = "PLACEHOLDER"  # on le recalculera après écriture
    return meta


@pytest.mark.asyncio
class TestApplyPatchHappyPath:
    async def test_success(self, workspace: Path):
        target = workspace / "target.py"
        new_content = "print('world')\n"

        # On doit connaître le hash cible à l'avance → on l'écrit temporairement
        target.write_text(new_content)
        expected_target_hash = hash_file(target)
        target.write_text("print('hello')\n")  # restaurer

        ctx = FakeContext(workspace_root=workspace)

        meta = meta_utils.new_meta()
        meta["resolved_path"] = str(target)
        meta["source_hash"] = hash_file(target)
        meta["target_hash"] = expected_target_hash

        apply_tool = FakeApplyTool(new_content=new_content)

        patch = "--- target.py\n+++ target.py\n@@\n-a\n+b\n"

        result = await apply_patch(apply_tool, patch, ctx, meta)

        assert result is True
        assert "Patch applied" in meta["timeline"]
        assert "Post-apply verification passed" in meta["timeline"]


@pytest.mark.asyncio
class TestApplyPatchErrors:
    async def test_empty_patch(self, workspace: Path):
        ctx = FakeContext(workspace_root=workspace)
        meta = meta_utils.new_meta()
        target = workspace / "target.py"
        meta["resolved_path"] = str(target)

        apply_tool = FakeApplyTool(new_content="x")
        assert await apply_patch(apply_tool, "", ctx, meta) is False

    async def test_missing_workspace(self, workspace: Path):
        ctx = FakeContext(workspace_root=None)
        meta = meta_utils.new_meta()

        apply_tool = FakeApplyTool(new_content="x")
        assert await apply_patch(apply_tool, "patch", ctx, meta) is False

    async def test_source_hash_mismatch(self, workspace: Path):
        target = workspace / "target.py"
        ctx = FakeContext(workspace_root=workspace)

        meta = meta_utils.new_meta()
        meta["resolved_path"] = str(target)
        meta["source_hash"] = "wrong"
        meta["target_hash"] = "t"

        apply_tool = FakeApplyTool(new_content="x")
        patch = "--- target.py\n+++ target.py\n"

        assert await apply_patch(apply_tool, patch, ctx, meta) is False
        assert "Source changed before apply" in meta["timeline"]

    async def test_apply_tool_returns_false(self, workspace: Path):
        target = workspace / "target.py"
        ctx = FakeContext(workspace_root=workspace)

        meta = meta_utils.new_meta()
        meta["resolved_path"] = str(target)
        meta["source_hash"] = hash_file(target)
        meta["target_hash"] = "t"

        apply_tool = FakeApplyTool(new_content="x")
        # On remplace run pour retourner False
        async def failing_run(patch, cwd):
            return False
        apply_tool.run = failing_run  # type: ignore[method-assign]

        patch = "--- target.py\n+++ target.py\n"
        assert await apply_patch(apply_tool, patch, ctx, meta) is False

    async def test_apply_tool_raises(self, workspace: Path):
        target = workspace / "target.py"
        ctx = FakeContext(workspace_root=workspace)

        meta = meta_utils.new_meta()
        meta["resolved_path"] = str(target)
        meta["source_hash"] = hash_file(target)
        meta["target_hash"] = "t"

        apply_tool = FakeApplyTool(
            new_content="x",
            exception=RuntimeError("boom"),
        )

        patch = "--- target.py\n+++ target.py\n"
        assert await apply_patch(apply_tool, patch, ctx, meta) is False

    async def test_target_hash_mismatch(self, workspace: Path):
        target = workspace / "target.py"
        ctx = FakeContext(workspace_root=workspace)

        meta = meta_utils.new_meta()
        meta["resolved_path"] = str(target)
        meta["source_hash"] = hash_file(target)
        meta["target_hash"] = "wrong_target_hash"

        apply_tool = FakeApplyTool(new_content="completely different")
        patch = "--- target.py\n+++ target.py\n"

        assert await apply_patch(apply_tool, patch, ctx, meta) is False
        assert "Post-apply verification failed" in meta["timeline"]


# Note : FakeToolResult importé dans conftest mais pas utilisé ici
_ = FakeToolResult
