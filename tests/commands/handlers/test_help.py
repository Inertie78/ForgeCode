# tests/commands/handlers/test_help.py

"""Tests du handler help."""

from __future__ import annotations

from forgecode.chat.tui.layout.status_bar import UIState
from forgecode.commands.adapters import CliContext, TuiContext
from forgecode.commands.handlers.help_command import help_handler


class _FakeRenderer:
    def __init__(self) -> None:
        self._state = UIState()
        self.rendered: list[str] = []

    @property
    def state(self) -> UIState:
        return self._state

    def render(self, text: str) -> None:
        self.rendered.append(text)

    async def confirm(self, prompt: str) -> bool:
        return True

    async def run_objective(self, objective: str, mode: str) -> None:
        return None


def test_help_cli_lists_cli_commands() -> None:
    rendered: list[str] = []
    ctx = CliContext(echo=rendered.append)
    help_handler(ctx, "")
    output = "\n".join(rendered)
    assert "version" in output
    assert "config" in output
    assert "doctor" in output


def test_help_tui_lists_tui_commands() -> None:
    renderer = _FakeRenderer()
    ctx = TuiContext(renderer)
    help_handler(ctx, "")
    output = "\n".join(renderer.rendered)
    assert "version" in output
    assert "status" in output
    assert "mode" in output
    assert "quit" in output
