# tests/e2e/test_patch_pipeline.py

import pytest
import hashlib

from pathlib import Path

from forgecode.agents.orchestrator.patch_pipeline import PatchPipeline
from forgecode.agents.orchestrator.backup_manager import FileBackupManager
from forgecode.agents.core.base_agent import AgentContext
from forgecode.core.context.context_manager import ContextManager
from forgecode.tools.base_tool import ToolResult

class FakeLLM:
    async def complete(self, prompt: str, **kwargs):
        return "def add(a: int, b: int) -> int:\n    return a + b"

    async def stream_completion(self, prompt: str, **kwargs):
        for tok in [
            "def add(a: int, b: int) -> int:\n",
            "    return a + b\n",
        ]:
            yield tok


class FakeReviewerStrict:
    async def run(self, ctx: AgentContext):
        return {"score": 100, "verdict": "accept", "comments": "ok"}


class FakeGenTool:
    async def run(self, **kwargs):
        source = (
            "def add(a, b):\n"
            "    return a - b\n"
        )

        target = (
            "def add(a, b):\n"
            "    return a + b\n"
        )

        def content_hash(content: str) -> str:
            """
            Doit être strictement identique à
            PatchPipeline._hash_file().
            """
            normalized = (
                content
                .replace("\r\n", "\n")
                .replace("\r", "\n")
            )

            # IMPORTANT :
            # Ne PAS ajouter artificiellement un '\n' final.
            #
            # _hash_file() hash exactement le contenu
            # après normalisation CRLF/CR -> LF.

            return hashlib.sha256(
                normalized.encode("utf-8")
            ).hexdigest()

        patch = (
            "--- math_utils.py\n"
            "+++ math_utils.py\n"
            "@@ -1,2 +1,2 @@\n"
            " def add(a, b):\n"
            "-    return a - b\n"
            "+    return a + b\n"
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
    async def run(self, patch: str, cwd: str):
        path = Path(cwd) / "math_utils.py"

        path.write_text(
            "def add(a, b):\n"
            "    return a + b\n",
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

@pytest.mark.asyncio
async def test_e2e_patch_pipeline(tmp_path):
    file = tmp_path / "math_utils.py"
    file.write_text("def add(a, b):\n    return a - b\n", encoding="utf-8")

    cm = ContextManager(str(tmp_path), max_tokens=200, strategy="lexical")
    ctx_files = await cm.build_context("math_utils")
    assert ctx_files

    tools = {
        "generate_patch_from_instructions": FakeGenTool(),
        "apply_patch": FakeApplyTool(),
    }

    backup_manager = FileBackupManager()
    reviewer_strict = FakeReviewerStrict()

    patch_pipeline = PatchPipeline(
        tools=tools,
        reviewer_strict=reviewer_strict,
        min_score=80,
        backup_manager=backup_manager,
    )

    ctx = AgentContext(
        user_input="Corrige la fonction add pour qu'elle additionne correctement.",
        history=[],
        workspace_root=str(tmp_path),
        metadata={},
    )

    result, meta = await patch_pipeline.run(
        ctx,
        path=str(file),
        args={"path": str(file)},
    )

    content = file.read_text(encoding="utf-8")

    assert "return a + b" in content
    assert "PATCH ACCEPTED" in result
    assert meta["reviews"]
