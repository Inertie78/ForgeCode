# tests/chat/tui/test_dispatch.py

"""Tests du SlashDispatcher (routing legacy + registre)."""

from __future__ import annotations

import pytest

from forgecode.chat.tui.commands.dispatch import SlashDispatcher
from forgecode.chat.tui.layout.status_bar import UIState
from forgecode.commands import build_default_registry
from tests.chat.tui._fakes import FakeTUI


class _FakeRenderer:
    def __init__(self) -> None:
        self.rendered: list[str] = []
        self.state = UIState()

    def render(self, text: str) -> None:
        self.rendered.append(text)

    async def confirm(self, prompt: str) -> bool:
        return True

    async def run_objective(self, objective: str, mode: str) -> None:
        return None


def _make_dispatcher(fake_tui: FakeTUI) -> SlashDispatcher:
    return SlashDispatcher(fake_tui, registry=build_default_registry())


@pytest.mark.asyncio
async def test_dispatch_help(fake_tui: FakeTUI):
    """``/help`` fonctionne via le registre."""
    fake_tui._renderer = _FakeRenderer()  # type: ignore[attr-defined]
    d = _make_dispatcher(fake_tui)
    await d.handle("/help")
    output = "\n".join(fake_tui._renderer.rendered)  # type: ignore[attr-defined]
    assert "Commandes disponibles" in output


@pytest.mark.asyncio
async def test_dispatch_unknown(fake_tui: FakeTUI):
    d = _make_dispatcher(fake_tui)
    await d.handle("/unknown")
    text = fake_tui.rendered_text()
    assert "commande inconnue" in text
