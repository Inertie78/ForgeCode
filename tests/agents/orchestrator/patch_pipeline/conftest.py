# tests/agents/orchestrator/patch_pipeline/conftest.py

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import pytest


# ---------------------------------------------------------
# Fakes pour le contexte et l'orchestrateur
# ---------------------------------------------------------

@dataclass
class FakeContext:
    workspace_root: Path | None = None
    metadata: dict[str, Any] = field(default_factory=dict)
    orchestrator: Any = None
    _last_patch: Any = None

    def set_last_patch(self, patch_data: Any) -> None:
        self._last_patch = patch_data

    def get_last_patch(self) -> Any:
        return self._last_patch


@dataclass
class FakeOrchestrator:
    last_patch: Any = None

    def set_last_patch(self, patch_data: Any) -> None:
        self.last_patch = patch_data


# ---------------------------------------------------------
# Fakes pour les tools
# ---------------------------------------------------------

@dataclass
class FakeToolResult:
    success: bool = True
    output: Any = None
    error: Any = None
    metadata: dict[str, Any] = field(default_factory=dict)


class FakeTool:
    """Tool générique avec un run() configurable."""

    def __init__(self, result: Any = None, exception: Exception | None = None):
        self._result = result
        self._exception = exception
        self.calls: list[dict[str, Any]] = []

    async def run(self, **kwargs):
        self.calls.append(kwargs)
        if self._exception is not None:
            raise self._exception
        return self._result


class FakeApplyTool:
    """Tool apply_patch qui écrit vraiment dans le fichier."""

    def __init__(self, new_content: str, exception: Exception | None = None):
        self._new_content = new_content
        self._exception = exception
        self.calls: list[dict[str, Any]] = []

    async def run(self, patch: str, cwd: str):
        self.calls.append({"patch": patch, "cwd": cwd})
        if self._exception is not None:
            raise self._exception

        target = None
        for line in patch.splitlines():
            if line.startswith("+++ "):
                target = line[4:].strip()
                if "\t" in target:
                    target = target.split("\t", 1)[0]
                break

        if target is None:
            return FakeToolResult(success=False, error="No target in patch")

        target_path = Path(cwd) / target
        target_path.write_text(self._new_content, encoding="utf-8")

        return FakeToolResult(success=True)


# ---------------------------------------------------------
# Fakes pour le backup manager
# ---------------------------------------------------------

class FakeBackupManager:
    def __init__(self, fail: bool = False):
        self.backups: dict[str, Path] = {}
        self.fail = fail
        self.restore_called = 0

    def backup(self, path: str) -> Path:
        if self.fail:
            raise RuntimeError("backup failed")

        src = Path(path)
        backup_path = src.with_suffix(src.suffix + ".bak")
        backup_path.write_bytes(src.read_bytes())
        self.backups[str(src)] = backup_path
        return backup_path

    def restore_all(self) -> None:
        self.restore_called += 1
        if self.fail:
            raise RuntimeError("restore failed")
        for original, backup in self.backups.items():
            Path(original).write_bytes(Path(backup).read_bytes())


# ---------------------------------------------------------
# Fakes pour le reviewer
# ---------------------------------------------------------

class FakeReviewer:
    def __init__(self, review: Any = None, exception: Exception | None = None):
        self._review = review
        self._exception = exception
        self.calls: list[Any] = []

    async def run(self, ctx):
        self.calls.append(ctx)
        if self._exception is not None:
            raise self._exception
        return self._review


# ---------------------------------------------------------
# Fixtures (typées explicitement en Any pour Pylance)
# ---------------------------------------------------------

@pytest.fixture
def workspace(tmp_path: Path) -> Path:
    """Workspace vide avec un fichier target.py."""
    ws = tmp_path / "workspace"
    ws.mkdir()
    (ws / "target.py").write_text("print('hello')\n", encoding="utf-8")
    return ws


@pytest.fixture
def ctx(workspace: Path) -> Any:
    """Contexte fake (duck-typé pour PatchPipeline)."""
    return FakeContext(workspace_root=workspace)


@pytest.fixture
def orchestrator() -> Any:
    """Orchestrateur fake (duck-typé pour PatchPipeline)."""
    return FakeOrchestrator()


@pytest.fixture
def backup_manager() -> Any:
    """Backup manager fake (duck-typé pour PatchPipeline)."""
    return FakeBackupManager()
