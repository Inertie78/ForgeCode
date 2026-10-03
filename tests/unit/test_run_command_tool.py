# tests/unit/test_run_command_tool.py

from __future__ import annotations

from pathlib import Path

import pytest

from forgecode.tools.system.run_command import RunCommandTool


class _TestSandbox:
    """Sandbox minimale utilisée pour tester RunCommandTool."""

    def __init__(self, root: Path) -> None:
        self.root = root.resolve()

    def resolve(self, path: str) -> Path:
        """Résout un chemin à l'intérieur de la sandbox."""

        candidate = (self.root / path).resolve()

        try:
            candidate.relative_to(self.root)
        except ValueError as exc:
            raise ValueError(
                f"Path escapes sandbox: {path}"
            ) from exc

        return candidate


class _TestContext:
    """Contexte minimal compatible avec ToolContextProtocol."""

    def __init__(self, sandbox: _TestSandbox) -> None:
        self.sandbox = sandbox
        self.registry = None
        self.workspace_root = sandbox.root


@pytest.mark.asyncio
async def test_shell_tool_basic_command(tmp_path: Path) -> None:
    sandbox = _TestSandbox(tmp_path)
    context = _TestContext(sandbox)

    tool = RunCommandTool(context=context)

    result = await tool.run(
        command="echo hello",
    )

    assert result.success
    assert result.error is None
    assert isinstance(result.output, str)
    assert "hello" in result.output

    assert result.metadata["command"] == "echo hello"
    assert result.metadata["returncode"] == 0
    assert result.metadata["cwd"] == str(tmp_path.resolve())
