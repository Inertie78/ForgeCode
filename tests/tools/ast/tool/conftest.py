# tests/tools/ast/tool/conftest.py

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

import pytest


# ---------------------------------------------------------
# Fakes pour le contexte
# ---------------------------------------------------------

class FakeSandbox:
    """Sandbox simple : résout les chemins sous `root`.

    Utilise ``os.path.normpath`` au lieu de ``Path.resolve()`` pour
    être indépendant du CWD (requis par pytest-xdist, qui peut changer
    de CWD entre workers).
    """

    def __init__(self, root: str):
        self.root = root

    def resolve(self, path: str) -> str:
        import os
        if os.path.isabs(path):
            return os.path.normpath(path)
        return os.path.normpath(os.path.join(self.root, path))


class FakeRegistry:
    """Registre de tools avec un write_file fake."""

    def __init__(self, write_tool: Any = None):
        self._tools = {"write_file": write_tool} if write_tool else {}

    def get(self, name: str):
        return self._tools.get(name)


@dataclass
class FakeContext:
    workspace_root: Path | None = None
    sandbox: Any = None
    registry: Any = None


class FakeWriteTool:
    """Tool write_file fake qui écrit vraiment sur disque."""

    def __init__(self):
        self.calls: list[dict[str, Any]] = []

    async def run(self, path: str, content: str):
        self.calls.append({"path": path, "content": content})
        Path(path).write_text(content, encoding="utf-8")
        return {"success": True}


class FakeLogger:
    """Logger silencieux qui capture les messages."""

    def __init__(self):
        self.debugs: list[str] = []
        self.infos: list[str] = []
        self.warnings: list[str] = []
        self.exceptions: list[str] = []

    def debug(self, msg: str, *args, **kwargs):
        self.debugs.append(msg % args if args else msg)

    def info(self, msg: str, *args, **kwargs):
        self.infos.append(msg % args if args else msg)

    def warning(self, msg: str, *args, **kwargs):
        self.warnings.append(msg % args if args else msg)

    def exception(self, msg: str, *args, **kwargs):
        self.exceptions.append(msg % args if args else msg)


# ---------------------------------------------------------
# Fixtures
# ---------------------------------------------------------

@pytest.fixture
def workspace(tmp_path: Path) -> Path:
    """Workspace vide."""
    ws = tmp_path / "workspace"
    ws.mkdir()
    return ws


@pytest.fixture
def sandbox(workspace: Path) -> FakeSandbox:
    return FakeSandbox(str(workspace))


@pytest.fixture
def context(workspace: Path, sandbox: FakeSandbox) -> FakeContext:
    return FakeContext(
        workspace_root=workspace,
        sandbox=sandbox,
        registry=FakeRegistry(),
    )


@pytest.fixture
def logger() -> FakeLogger:
    return FakeLogger()


@pytest.fixture
def sample_python_file(workspace: Path) -> Path:
    """Crée un fichier Python d'exemple dans le workspace."""
    target = workspace / "sample.py"
    target.write_text(
        '"""Module docstring."""\n'
        "\n"
        "import os\n"
        "from pathlib import Path\n"
        "\n"
        "\n"
        "def foo(x, y):\n"
        '    """Foo function."""\n'
        "    return x + y\n"
        "\n"
        "\n"
        "def bar():\n"
        "    return 42\n"
        "\n"
        "\n"
        "class MyClass:\n"
        "    def method(self):\n"
        "        return 1\n",
        encoding="utf-8",
    )
    return target
