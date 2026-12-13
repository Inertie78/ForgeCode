# tests/commands/handlers/test_files_model_run.py

"""Tests des handlers files, model, run (TUI only)."""

from __future__ import annotations

from pathlib import Path

from forgecode.chat.tui.layout.status_bar import UIState
from forgecode.commands.adapters import CliContext, TuiContext
from forgecode.commands.handlers.files import files_handler
from forgecode.commands.handlers.model import model_handler
from forgecode.commands.handlers.run import run_handler


class _FakeRenderer:
    def __init__(self, state: UIState | None = None) -> None:
        self._state = state or UIState()
        self.rendered: list[str] = []
        self._run_calls: list[tuple[str, str]] = []

    @property
    def state(self) -> UIState:
        return self._state

    def render(self, text: str) -> None:
        self.rendered.append(text)

    async def confirm(self, prompt: str) -> bool:
        return True

    async def run_objective(self, objective: str, mode: str) -> None:
        self._run_calls.append((objective, mode))


def _ctx(state: UIState | None = None) -> tuple[TuiContext, _FakeRenderer]:
    renderer = _FakeRenderer(state)
    return TuiContext(renderer), renderer


# --- files ---


def test_files_no_workspace(tmp_path: Path, monkeypatch) -> None:
    """Sans workspace/, message d'erreur (CWD vide)."""
    monkeypatch.chdir(tmp_path)
    ctx, renderer = _ctx()
    files_handler(ctx, "")
    assert any("introuvable" in line for line in renderer.rendered)


def test_files_with_workspace(tmp_path: Path, monkeypatch) -> None:
    """Avec workspace/, liste les fichiers."""
    monkeypatch.chdir(tmp_path)
    workspace = tmp_path / "workspace"
    workspace.mkdir()
    (workspace / "hello.txt").write_text("hello")
    (workspace / "test.py").write_text("pass")
    ctx, renderer = _ctx()
    files_handler(ctx, "")
    output = "\n".join(renderer.rendered)
    assert "hello.txt" in output
    assert "test.py" in output


def test_files_ignores_args() -> None:
    """Les args sont ignorés (ADR-017)."""
    ctx, renderer = _ctx()
    files_handler(ctx, "/autre/path")
    assert len(renderer.rendered) == 1


# --- model ---


def test_model_usage() -> None:
    ctx, renderer = _ctx()
    model_handler(ctx, "")
    assert "usage: /model" in renderer.rendered[0]


def test_model_list_fallback() -> None:
    ctx, renderer = _ctx()
    model_handler(ctx, "list")
    assert len(renderer.rendered) >= 1


# --- run ---


async def test_run_empty_objective() -> None:
    ctx, renderer = _ctx()
    await run_handler(ctx, "")
    assert "usage: /run" in renderer.rendered[0]


async def test_run_tui_calls_run_objective() -> None:
    ctx, renderer = _ctx(UIState(mode="react"))
    await run_handler(ctx, "create hello.txt")
    assert renderer._run_calls == [("create hello.txt", "react")]


async def test_run_cli_rejected() -> None:
    rendered: list[str] = []
    ctx = CliContext(echo=rendered.append)
    await run_handler(ctx, "objective")
    assert "TUI-only" in rendered[0]
