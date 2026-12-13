# tests/chat/tui/test_dispatcher_memory.py

"""Tests du routage spécial /memory (5c.3)."""

from __future__ import annotations

from forgecode.chat.tui.commands.dispatch import SlashDispatcher
from forgecode.commands import build_default_registry
from tests.chat.tui._fakes import FakeTUI


class _FakeRenderer:
    def __init__(self) -> None:
        from forgecode.chat.tui.layout.status_bar import UIState
        self.rendered: list[str] = []
        self.state = UIState()

    def render(self, text: str) -> None:
        self.rendered.append(text)

    async def confirm(self, prompt: str) -> bool:
        return True

    async def run_objective(self, objective: str, mode: str) -> None:
        return None


def _make_tui() -> tuple[FakeTUI, _FakeRenderer]:
    tui = FakeTUI()
    renderer = _FakeRenderer()
    tui._renderer = renderer  # type: ignore[attr-defined]
    return tui, renderer


async def test_memory_no_subcommand_shows_help() -> None:
    """``/memory`` sans sous-commande affiche l'aide."""
    tui, renderer = _make_tui()
    dispatcher = SlashDispatcher(tui, registry=build_default_registry())
    await dispatcher.handle("/memory")
    output = "\n".join(renderer.rendered)
    assert "/memory procedural" in output
    assert "CLI only" in output


async def test_memory_stats_deprecated_warning() -> None:
    """``/memory stats`` affiche un warning + route vers procedural."""
    tui, renderer = _make_tui()
    dispatcher = SlashDispatcher(tui, registry=build_default_registry())
    await dispatcher.handle("/memory stats")
    output = "\n".join(renderer.rendered)
    assert "déprécié" in output
    assert "memory procedural stats" in output
    # Vérifie que la commande a bien été routée (mémoire procédurale)
    assert "mémoire procédurale" in output or "indisponible" in output


async def test_memory_procedural_routes() -> None:
    """``/memory procedural stats`` fonctionne."""
    tui, renderer = _make_tui()
    dispatcher = SlashDispatcher(tui, registry=build_default_registry())
    await dispatcher.handle("/memory procedural stats")
    output = "\n".join(renderer.rendered)
    assert "mémoire procédurale" in output or "indisponible" in output


async def test_memory_long_term_rejected() -> None:
    """``/memory long-term stats`` est refusé en TUI."""
    tui, renderer = _make_tui()
    dispatcher = SlashDispatcher(tui, registry=build_default_registry())
    await dispatcher.handle("/memory long-term stats")
    output = "\n".join(renderer.rendered)
    assert "CLI only" in output


async def test_memory_search_suggests_cli() -> None:
    """``/memory search`` suggère la CLI."""
    tui, renderer = _make_tui()
    dispatcher = SlashDispatcher(tui, registry=build_default_registry())
    await dispatcher.handle("/memory search foo")
    output = "\n".join(renderer.rendered)
    assert "CLI only" in output
    assert "forge memory long-term search" in output


async def test_memory_unknown_subcommand() -> None:
    """``/memory foo`` → sous-commande inconnue."""
    tui, renderer = _make_tui()
    dispatcher = SlashDispatcher(tui, registry=build_default_registry())
    await dispatcher.handle("/memory foo")
    output = "\n".join(renderer.rendered)
    assert "sous-commande mémoire inconnue" in output
