# tests/unit/test_file_tools.py

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest

from forgecode.tools.base_tool import SandboxProtocol, ToolContextProtocol
from forgecode.tools.system.read_file import ReadFileTool
from forgecode.tools.system.write_file import WriteFileTool


# ============================================================================
# TEST SANDBOX
# ============================================================================


class _TestSandbox:
    """
    Sandbox minimale utilisée par les tests.

    Elle respecte le contrat SandboxProtocol :
        - root: Path
        - resolve(path: str) -> Path
    """

    def __init__(self, root: Path) -> None:
        self._root = root.resolve()

    @property
    def root(self) -> Path:
        """Racine de la sandbox."""
        return self._root

    def resolve(self, path: str) -> Path:
        """
        Résout un chemin à l'intérieur de la sandbox.

        Lève ValueError si le chemin tente de sortir
        de la sandbox.
        """

        candidate = (self._root / path).resolve()

        try:
            candidate.relative_to(self._root)
        except ValueError as exc:
            raise ValueError(
                f"Path escapes sandbox: {path}"
            ) from exc

        return candidate


# ============================================================================
# TEST CONTEXT
# ============================================================================


class _TestContext:
    """
    Contexte minimal compatible avec ToolContextProtocol.
    """

    def __init__(self, sandbox: SandboxProtocol) -> None:
        self._sandbox = sandbox
        self._registry: Any = None
        self._workspace_root: str | Path | None = sandbox.root

    @property
    def sandbox(self) -> SandboxProtocol | None:
        """Sandbox associée au contexte."""
        return self._sandbox

    @property
    def registry(self) -> Any:
        """Registre des tools."""
        return self._registry

    @property
    def workspace_root(self) -> str | Path | None:
        """Racine du workspace."""
        return self._workspace_root


# ============================================================================
# TEST
# ============================================================================


@pytest.mark.asyncio
async def test_file_tools_read_write(tmp_path: Path) -> None:
    sandbox = _TestSandbox(tmp_path)
    context = _TestContext(sandbox)

    writer = WriteFileTool(context=context)
    reader = ReadFileTool(context=context)

    # ------------------------------------------------------------------
    # WRITE
    # ------------------------------------------------------------------

    write_result = await writer.run(
        path="test.txt",
        content="hello world",
    )

    assert write_result.success
    assert write_result.output == "File written: test.txt"

    # ------------------------------------------------------------------
    # READ
    # ------------------------------------------------------------------

    read_result = await reader.run(
        path="test.txt",
    )

    assert read_result.success
    assert read_result.output == "hello world"

    # ------------------------------------------------------------------
    # VERIFY REAL FILE
    # ------------------------------------------------------------------

    assert (tmp_path / "test.txt").read_text(
        encoding="utf-8",
    ) == "hello world"
