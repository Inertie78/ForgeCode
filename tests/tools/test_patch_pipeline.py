# tests/tools/test_patch_pipeline.py

import pytest
import hashlib

from forgecode.agents.orchestrator.patch_pipeline import PatchPipeline
from forgecode.agents.orchestrator.backup_manager import FileBackupManager
from forgecode.agents.core.base_agent import AgentContext
from forgecode.tools.base_tool import ToolResult
from pathlib import Path

class FakeGenTool:
    async def run(self, **kwargs):
        source = "old\n"
        target = "new\n"

        def content_hash(content: str) -> str:
            normalized = (
                content
                .replace("\r\n", "\n")
                .replace("\r", "\n")
            )

            return hashlib.sha256(
                normalized.encode("utf-8")
            ).hexdigest()

        patch = (
            "--- x.txt\n"
            "+++ x.txt\n"
            "@@ -1 +1 @@\n"
            "-old\n"
            "+new\n"
        )

        return ToolResult(
            success=True,
            output=patch,
            error=None,
            metadata={
                "patch": patch,
                "changed": True,
                "source_hash": content_hash(source),
                "target_hash": content_hash(target),
            },
        )


class FakeApplyTool:
    async def run(self, patch, cwd):
        expected_patch = (
            "--- x.txt\n"
            "+++ x.txt\n"
            "@@ -1 +1 @@\n"
            "-old\n"
            "+new\n"
        )

        if patch != expected_patch:
            return ToolResult(
                success=False,
                output={
                    "stdout": "",
                    "stderr": "unexpected patch",
                },
                error="Unexpected patch",
                metadata={},
            )

        file = Path(cwd) / "x.txt"

        file.write_text(
            "new\n",
            encoding="utf-8",
        )

        return ToolResult(
            success=True,
            output={
                "stdout": "",
                "stderr": "",
            },
            error=None,
            metadata={},
        )


class FakeReviewerAccept:
    async def run(self, ctx):
        return {
            "score": 100,
            "verdict": "accept",
            "comments": "ok",
        }


class FakeReviewerReject:
    async def run(self, ctx):
        return {
            "score": 10,
            "verdict": "reject",
            "comments": "bad",
        }


def AgentContextPath(path):
    from pathlib import Path

    return Path(path)


@pytest.mark.asyncio
async def test_patch_pipeline_accept(tmp_path):
    file = tmp_path / "x.txt"

    file.write_text(
        "old\n",
        encoding="utf-8",
    )

    tools = {
        "generate_patch_from_instructions": FakeGenTool(),
        "apply_patch": FakeApplyTool(),
    }

    pipeline = PatchPipeline(
        tools=tools,
        reviewer_strict=FakeReviewerAccept(),
        min_score=80,
        backup_manager=FileBackupManager(),
    )

    ctx = AgentContext(
        user_input="",
        history=[],
        workspace_root=str(tmp_path),
        metadata={},
    )

    result, meta = await pipeline.run(
        ctx,
        path=str(file),
        args={"path": str(file)},
    )

    assert "PATCH ACCEPTED" in result
    assert file.read_text(
        encoding="utf-8"
    ) == "new\n"

    assert meta["reviews"]
    assert meta["patch_diff"]
    assert meta["patch_diff"] != ""

    assert any(
        "Patch generated" in t
        for t in meta["timeline"]
    )

    assert any(
        "Patch applied" in t
        for t in meta["timeline"]
    )

    assert any(
        "ReviewStrict" in t
        for t in meta["timeline"]
    )

    assert ctx.metadata["last_patch"]

    assert (
        ctx.metadata["patch_diff"]
        == meta["patch_diff"]
    )


@pytest.mark.asyncio
async def test_patch_pipeline_reject_triggers_rollback(
    tmp_path,
):
    file = tmp_path / "x.txt"

    file.write_text(
        "old\n",
        encoding="utf-8",
    )

    tools = {
        "generate_patch_from_instructions": FakeGenTool(),
        "apply_patch": FakeApplyTool(),
    }

    bm = FileBackupManager()

    pipeline = PatchPipeline(
        tools=tools,
        reviewer_strict=FakeReviewerReject(),
        min_score=80,
        backup_manager=bm,
    )

    ctx = AgentContext(
        user_input="",
        history=[],
        workspace_root=str(tmp_path),
        metadata={},
    )

    result, meta = await pipeline.run(
        ctx,
        path=str(file),
        args={"path": str(file)},
    )

    assert "REJECTED PATCH" in result

    assert file.read_text(
        encoding="utf-8"
    ) == "old\n"

    assert any(
        "Patch applied" in t
        for t in meta["timeline"]
    )

    assert any(
        "Rollback" in t
        for t in meta["timeline"]
    )


@pytest.mark.asyncio
async def test_patch_pipeline_missing_tools(tmp_path):
    file = tmp_path / "x.txt"
    file.write_text("old")

    tools = {}

    pipeline = PatchPipeline(
        tools=tools,
        reviewer_strict=FakeReviewerAccept(),
        min_score=80,
        backup_manager=FileBackupManager(),
    )

    ctx = AgentContext(
        user_input="",
        history=[],
        workspace_root=str(tmp_path),
        metadata={},
    )

    result, meta = await pipeline.run(
        ctx,
        path=str(file),
        args={"path": str(file)},
    )

    assert "ERROR" in result
    assert any(
        "Missing tool" in t
        for t in meta["timeline"]
    )

@pytest.mark.asyncio
async def test_patch_pipeline_rejects_missing_hashes(tmp_path):
    file = tmp_path / "x.txt"
    file.write_text("old\n")

    class FakeGenWithoutHashes:
        async def run(self, **kwargs):
            patch = (
                "--- x.txt\n"
                "+++ x.txt\n"
                "@@ -1 +1 @@\n"
                "-old\n"
                "+new\n"
            )

            return ToolResult(
                success=True,
                output=patch,
                error=None,
                metadata={
                    "patch": patch,
                    "changed": True,
                },
            )

    tools = {
        "generate_patch_from_instructions": (
            FakeGenWithoutHashes()
        ),
        "apply_patch": FakeApplyTool(),
    }

    pipeline = PatchPipeline(
        tools=tools,
        reviewer_strict=FakeReviewerAccept(),
        min_score=80,
        backup_manager=FileBackupManager(),
    )

    ctx = AgentContext(
        user_input="",
        history=[],
        workspace_root=str(tmp_path),
        metadata={},
    )

    result, meta = await pipeline.run(
        ctx,
        path=str(file),
        args={"path": str(file)},
    )

    assert result == "ERROR: No patch generated"
    assert "Source hash missing" in meta["timeline"]
    assert meta["last_error"] == (
        "Generated patch does not contain source_hash"
    )

    # Le fichier ne doit surtout pas avoir été modifié.
    assert file.read_text() == "old\n"
