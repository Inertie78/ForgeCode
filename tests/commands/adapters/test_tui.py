# tests/commands/adapters/test_tui.py

"""Tests de ``TuiContext`` et du Protocol ``TuiRenderer``."""

from __future__ import annotations

from typing import Any

from forgecode.commands import CommandContext
from forgecode.commands.adapters import TuiContext, TuiRenderer


class FakeRenderer:
    """Renderer en mémoire pour les tests."""

    def __init__(self, *, confirm_answer: bool = True) -> None:
        self.rendered: list[str] = []
        self.prompts: list[str] = []
        self._confirm_answer = confirm_answer
        self._state: Any = None

    @property
    def state(self) -> Any:
        """État de TUI (``None`` par défaut en test)."""
        return self._state

    def render(self, text: str) -> None:
        self.rendered.append(text)

    async def confirm(self, prompt: str) -> bool:
        self.prompts.append(prompt)
        return self._confirm_answer

    async def run_objective(self, objective: str, mode: str) -> None:  # noqa: ARG002
        """No-op : les fakes ne lancent pas de run."""
        return None


def test_tui_context_render_delegates() -> None:
    renderer = FakeRenderer()
    ctx = TuiContext(renderer)
    ctx.render("hello")
    assert renderer.rendered == ["hello"]


async def test_tui_context_confirm_delegates() -> None:
    renderer = FakeRenderer(confirm_answer=False)
    ctx = TuiContext(renderer)
    assert await ctx.confirm("ok ?") is False
    assert renderer.prompts == ["ok ?"]


async def test_tui_context_confirm_true() -> None:
    renderer = FakeRenderer(confirm_answer=True)
    ctx = TuiContext(renderer)
    assert await ctx.confirm("ok ?") is True


def test_tui_context_is_interactive() -> None:
    ctx = TuiContext(FakeRenderer())
    assert ctx.is_interactive() is True


def test_tui_context_satisfies_protocol() -> None:
    ctx: CommandContext = TuiContext(FakeRenderer())
    assert hasattr(ctx, "render")
    assert hasattr(ctx, "confirm")
    assert hasattr(ctx, "is_interactive")
    assert hasattr(ctx, "state")
    assert hasattr(ctx, "run_objective")


def test_fake_renderer_satisfies_tui_renderer_protocol() -> None:
    """``FakeRenderer`` est structurellement conforme à ``TuiRenderer``."""
    renderer: TuiRenderer = FakeRenderer()
    assert hasattr(renderer, "render")
    assert hasattr(renderer, "confirm")
    assert hasattr(renderer, "state")
    assert hasattr(renderer, "run_objective")
