# tests/chat/tui/test_dispatcher_consistency.py

"""Tests de cohérence entre le registre et ``SlashDispatcher`` (TUI).

Vérifie que chaque commande ``transports={"tui"}`` est accessible
via ``SlashDispatcher``, et que les commandes CLI-only sont bien
exclues.
"""

from __future__ import annotations

import pytest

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


def _make_tui() -> tuple[FakeTUI, _FakeRenderer]:
    tui = FakeTUI()
    renderer = _FakeRenderer()
    tui._renderer = renderer  # type: ignore[attr-defined]
    return tui, renderer


#: Commandes du registre avec ``transports={"tui"}`` (ou ``{"cli", "tui"}``)
TUI_COMMANDS = [
    c.name for c in build_default_registry().list("tui")
]

#: Commandes du registre avec ``transports={"cli"}`` (exclues de TUI)
CLI_ONLY_COMMANDS = [
    c.name for c in build_default_registry().list("cli")
    if "tui" not in c.transports
]


def test_registry_has_tui_commands() -> None:
    """Au moins une commande est disponible en TUI."""
    assert len(TUI_COMMANDS) >= 3, (
        f"attendu >=3 commandes TUI, trouvé : {TUI_COMMANDS}"
    )


@pytest.mark.parametrize("command", TUI_COMMANDS)
async def test_tui_command_accessible(command: str) -> None:
    """Chaque commande ``transports={"tui"}`` est accessible via ``/cmd``."""
    tui, _ = _make_tui()
    dispatcher = SlashDispatcher(tui, registry=build_default_registry())
    await dispatcher.handle(f"/{command}")
    # Pas de "commande inconnue" : la commande est reconnue
    text = tui.rendered_text()
    assert "commande inconnue" not in text, (
        f"/{command} devrait être reconnue en TUI"
    )


@pytest.mark.parametrize("command", CLI_ONLY_COMMANDS)
async def test_cli_only_command_rejected_in_tui(command: str) -> None:
    """Chaque commande ``transports={"cli"}`` est rejetée en TUI."""
    tui, _renderer = _make_tui()
    dispatcher = SlashDispatcher(tui, registry=build_default_registry())
    await dispatcher.handle(f"/{command}")
    text = tui.rendered_text()
    assert "commande inconnue" in text, (
        f"/{command} devrait être rejetée en TUI (CLI-only)"
    )
