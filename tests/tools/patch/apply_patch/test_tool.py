# tests/tools/patch/apply_patch/test_tool.py

from __future__ import annotations

from pathlib import Path
from unittest.mock import AsyncMock, patch

import pytest

from tests.tools.patch.apply_patch.conftest import (
    FakeContext,
    FakeSandbox,
)
from forgecode.tools.patch.apply_patch import ApplyPatchTool


# ---------------------------------------------------------------------------
# API publique
# ---------------------------------------------------------------------------


def test_tool_name():
    assert ApplyPatchTool.name == "apply_patch"


def test_tool_description():
    assert ApplyPatchTool.description


# ---------------------------------------------------------------------------
# Validation
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_invalid_patch_returns_error(tmp_path: Path):
    tool = ApplyPatchTool()

    result = await tool.run(
        patch="invalid patch",
        cwd=str(tmp_path),
    )

    assert result.success is False
    assert result.error is not None
    assert "Invalid unified diff" in result.error


@pytest.mark.asyncio
async def test_missing_patch_returns_error(tmp_path: Path):
    tool = ApplyPatchTool()

    result = await tool.run(patch="", cwd=str(tmp_path))

    assert result.success is False
    assert result.error is not None


# ---------------------------------------------------------------------------
# Sandbox
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_no_sandbox_returns_error(tmp_path: Path):
    """Sans sandbox, on ne peut pas résoudre le cwd."""
    tool = ApplyPatchTool()

    result = await tool.run(
        patch=(
            "--- a/file.py\n"
            "+++ b/file.py\n"
            "@@ -1,1 +1,1 @@\n"
            "-x\n"
            "+y\n"
        ),
        cwd=str(tmp_path),
    )

    assert result.success is False
    assert result.error is not None
    assert "Invalid patch working directory" in result.error


# ---------------------------------------------------------------------------
# Intégration (avec sandbox factice, mais subprocess mocké)
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_success_with_mocked_subprocess(tmp_path: Path):
    sandbox = FakeSandbox(tmp_path)
    context = FakeContext(sandbox)
    tool = ApplyPatchTool(context=context)

    with patch(
        "forgecode.tools.patch.apply_patch.tool.run_patch_command",
        new=AsyncMock(return_value=("apply", 0, "done", "")),
    ):
        result = await tool.run(
            patch=(
                "--- a/file.py\n"
                "+++ b/file.py\n"
                "@@ -1,1 +1,1 @@\n"
                "-x\n"
                "+y\n"
            ),
            cwd=".",
        )

    assert result.success is True
    assert result.output is not None
    assert result.output["returncode"] == 0
    assert result.output["stdout"] == "done"


@pytest.mark.asyncio
async def test_dry_run_failure_with_mocked_subprocess(tmp_path: Path):
    sandbox = FakeSandbox(tmp_path)
    context = FakeContext(sandbox)
    tool = ApplyPatchTool(context=context)

    with patch(
        "forgecode.tools.patch.apply_patch.tool.run_patch_command",
        new=AsyncMock(return_value=("dry-run", 1, "", "failed")),
    ):
        result = await tool.run(
            patch=(
                "--- a/file.py\n"
                "+++ b/file.py\n"
                "@@ -1,1 +1,1 @@\n"
                "-x\n"
                "+y\n"
            ),
            cwd=".",
        )

    assert result.success is False
    assert result.error == "Patch validation failed."
    assert result.metadata["phase"] == "dry-run"


@pytest.mark.asyncio
async def test_apply_failure_with_mocked_subprocess(tmp_path: Path):
    sandbox = FakeSandbox(tmp_path)
    context = FakeContext(sandbox)
    tool = ApplyPatchTool(context=context)

    with patch(
        "forgecode.tools.patch.apply_patch.tool.run_patch_command",
        new=AsyncMock(return_value=("apply", 1, "", "apply failed")),
    ):
        result = await tool.run(
            patch=(
                "--- a/file.py\n"
                "+++ b/file.py\n"
                "@@ -1,1 +1,1 @@\n"
                "-x\n"
                "+y\n"
            ),
            cwd=".",
        )

    assert result.success is False
    assert result.error == "Patch failed to apply."
    assert result.metadata["phase"] == "apply"


# ---------------------------------------------------------------------------
# Façades internes (compat)
# ---------------------------------------------------------------------------


def test_facade_validate_patch():
    tool = ApplyPatchTool()
    assert tool._validate_patch("invalid") is not None


def test_facade_validate_patch_paths(tmp_path: Path):
    tool = ApplyPatchTool()
    patch_str = (
        "--- a/file.py\n"
        "+++ b/file.py\n"
        "@@ -1,1 +1,1 @@\n"
        "-x\n"
        "+y\n"
    )
    assert tool._validate_patch_paths(patch_str, str(tmp_path)) is None
