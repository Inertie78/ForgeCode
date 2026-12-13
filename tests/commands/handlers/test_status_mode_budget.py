# tests/commands/handlers/test_status_mode_budget.py

"""Tests des handlers status, mode, budget (TUI only)."""

from __future__ import annotations

from forgecode.chat.tui.layout.status_bar import UIState
from forgecode.commands.adapters import CliContext, TuiContext
from forgecode.commands.handlers.budget import budget_handler
from forgecode.commands.handlers.mode import mode_handler
from forgecode.commands.handlers.status import status_handler


class _FakeRenderer:
    """Renderer minimal avec state (pour TuiContext.state)."""

    def __init__(self, state: UIState | None = None) -> None:
        self._state = state or UIState()
        self.rendered: list[str] = []

    @property
    def state(self) -> UIState:
        return self._state

    def render(self, text: str) -> None:
        self.rendered.append(text)

    async def confirm(self, prompt: str) -> bool:
        return True

    async def run_objective(self, objective: str, mode: str) -> None:  # noqa: ARG002
        """No-op : les fakes ne lancent pas de run."""
        return None


def _ctx(state: UIState | None = None) -> tuple[TuiContext, _FakeRenderer]:
    renderer = _FakeRenderer(state)
    return TuiContext(renderer), renderer


# --- status ---


def test_status_renders_state() -> None:
    state = UIState(mode="react", budget_used=3, budget_max=10)
    ctx, renderer = _ctx(state)
    status_handler(ctx, "")
    assert len(renderer.rendered) == 1
    assert "mode=react" in renderer.rendered[0]
    assert "budget=3/10" in renderer.rendered[0]


def test_status_ignores_args() -> None:
    ctx, renderer = _ctx()
    status_handler(ctx, "garbage")
    assert "mode=" in renderer.rendered[0]


def test_status_without_state() -> None:
    """En CLI (state=None), status affiche un message d'indisponibilité."""
    rendered: list[str] = []
    ctx = CliContext(echo=rendered.append)
    status_handler(ctx, "")
    assert "status indisponible hors TUI" in rendered[0]


# --- mode ---


def test_mode_changes_state() -> None:
    ctx, renderer = _ctx()
    mode_handler(ctx, "react")
    assert renderer.state.mode == "react"
    assert "mode → react" in renderer.rendered[0]


def test_mode_invalid() -> None:
    ctx, renderer = _ctx()
    mode_handler(ctx, "invalid")
    assert "usage:" in renderer.rendered[0]
    assert renderer.state.mode == "autonomous"


def test_mode_empty_args() -> None:
    ctx, renderer = _ctx()
    mode_handler(ctx, "")
    assert "usage:" in renderer.rendered[0]


def test_mode_without_state() -> None:
    rendered: list[str] = []
    ctx = CliContext(echo=rendered.append)
    mode_handler(ctx, "react")
    assert "mode indisponible hors TUI" in rendered[0]


# --- budget ---


def test_budget_changes_state() -> None:
    ctx, renderer = _ctx()
    budget_handler(ctx, "20")
    assert renderer.state.budget_max == 20
    assert "budget max → 20" in renderer.rendered[0]


def test_budget_invalid() -> None:
    ctx, renderer = _ctx()
    budget_handler(ctx, "abc")
    assert "usage:" in renderer.rendered[0]
    assert renderer.state.budget_max == 10


def test_budget_negative() -> None:
    ctx, renderer = _ctx()
    budget_handler(ctx, "-5")
    assert "usage:" in renderer.rendered[0]


def test_budget_without_state() -> None:
    rendered: list[str] = []
    ctx = CliContext(echo=rendered.append)
    budget_handler(ctx, "20")
    assert "budget indisponible hors TUI" in rendered[0]
