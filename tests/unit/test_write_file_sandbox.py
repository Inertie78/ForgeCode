# tests/unit/test_write_file_sandbox.py

from __future__ import annotations

from pathlib import Path

import pytest

from forgecode.tools.system.write_file import WriteFileTool


class _TestSandbox:
    """Sandbox minimale utilisée pour tester les tools."""

    def __init__(self, root: Path) -> None:
        self.root = root.resolve()

    def resolve(self, path: str) -> Path:
        """
        Résout un chemin tout en empêchant toute évasion.
        """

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
async def test_sandbox_prevents_escape(tmp_path: Path) -> None:
    sandbox = _TestSandbox(tmp_path)
    context = _TestContext(sandbox)

    writer = WriteFileTool(context=context)

    result = await writer.run(
        path="../escape.txt",
        content="x",
    )

    assert not result.success
    assert result.output is None
    assert result.error is not None
    assert "Path escapes sandbox" in result.error

    assert not (tmp_path.parent / "escape.txt").exists()
