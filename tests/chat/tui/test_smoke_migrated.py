# tests/chat/tui/test_smoke_migrated.py

"""Tests de fumée : les commandes migrées répondent en TUI."""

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


#: Commandes migrées avec ``transports={"cli", "tui"}``
MIGRATED_TUI = [
    c.name for c in build_default_registry().list("tui")
]


@pytest.mark.parametrize("command", MIGRATED_TUI)
async def test_migrated_command_renders_output(command: str) -> None:
    """Chaque commande migrée en TUI produit un rendu."""
    _tui, renderer = _make_tui()
    dispatcher = SlashDispatcher(_tui, registry=build_default_registry())
    await dispatcher.handle(f"/{command}")
    assert len(renderer.rendered) >= 1, (
        f"/{command} devrait produire au moins un rendu"
    )


async def test_version_in_tui() -> None:
    """``/version`` affiche la version."""
    _tui, renderer = _make_tui()
    dispatcher = SlashDispatcher(_tui, registry=build_default_registry())
    await dispatcher.handle("/version")
    output = "\n".join(renderer.rendered)
    assert "ForgeCode" in output
    assert "Python" in output


async def test_config_in_tui() -> None:
    """``/config`` affiche la configuration."""
    _tui, renderer = _make_tui()
    dispatcher = SlashDispatcher(_tui, registry=build_default_registry())
    await dispatcher.handle("/config")
    output = "\n".join(renderer.rendered)
    assert "Configuration ForgeCode" in output


async def test_sandbox_in_tui() -> None:
    """``/sandbox`` affiche les permissions."""
    _tui, renderer = _make_tui()
    dispatcher = SlashDispatcher(_tui, registry=build_default_registry())
    await dispatcher.handle("/sandbox")
    output = "\n".join(renderer.rendered)
    assert "Permissions sandbox" in output


async def test_help_in_tui_lists_registry() -> None:
    """``/help`` en TUI liste les commandes du registre."""
    _tui, renderer = _make_tui()
    dispatcher = SlashDispatcher(_tui, registry=build_default_registry())
    await dispatcher.handle("/help")
    output = "\n".join(renderer.rendered)
    assert "version" in output
    assert "status" in output

async def test_status_in_tui() -> None:
    """``/status`` affiche l'état de la session."""
    _tui, renderer = _make_tui()
    dispatcher = SlashDispatcher(_tui, registry=build_default_registry())
    await dispatcher.handle("/status")
    output = "\n".join(renderer.rendered)
    assert "mode=" in output


async def test_mode_in_tui() -> None:
    """``/mode react`` change le mode."""
    _tui, renderer = _make_tui()
    dispatcher = SlashDispatcher(_tui, registry=build_default_registry())
    await dispatcher.handle("/mode react")
    output = "\n".join(renderer.rendered)
    assert "mode → react" in output


async def test_budget_in_tui() -> None:
    """``/budget 20`` change le budget."""
    _tui, renderer = _make_tui()
    dispatcher = SlashDispatcher(_tui, registry=build_default_registry())
    await dispatcher.handle("/budget 20")
    output = "\n".join(renderer.rendered)
    assert "budget max → 20" in output

async def test_files_in_tui() -> None:
    """``/files`` liste les fichiers du workspace."""
    _tui, renderer = _make_tui()
    dispatcher = SlashDispatcher(_tui, registry=build_default_registry())
    await dispatcher.handle("/files")
    output = "\n".join(renderer.rendered)
    assert "Fichiers" in output or "introuvable" in output or "aucun fichier" in output


async def test_model_in_tui() -> None:
    """``/model`` affiche l'usage ou la liste."""
    _tui, renderer = _make_tui()
    dispatcher = SlashDispatcher(_tui, registry=build_default_registry())
    await dispatcher.handle("/model")
    output = "\n".join(renderer.rendered)
    assert "usage: /model" in output or "Modèles" in output


async def test_run_in_tui() -> None:
    """``/run`` affiche l'usage sans objectif."""
    _tui, renderer = _make_tui()
    dispatcher = SlashDispatcher(_tui, registry=build_default_registry())
    await dispatcher.handle("/run")
    output = "\n".join(renderer.rendered)
    assert "usage: /run" in output

async def test_memory_procedural_in_tui() -> None:
    """``/memory.procedural stats`` est reconnu."""
    _tui, renderer = _make_tui()
    dispatcher = SlashDispatcher(_tui, registry=build_default_registry())
    await dispatcher.handle("/memory.procedural stats")
    output = "\n".join(renderer.rendered)
    assert "mémoire procédurale" in output or "indisponible" in output


async def test_memory_procedural_alias() -> None:
    """L'alias ``/memory-proc stats`` fonctionne."""
    _tui, renderer = _make_tui()
    dispatcher = SlashDispatcher(_tui, registry=build_default_registry())
    await dispatcher.handle("/memory-proc stats")
    output = "\n".join(renderer.rendered)
    assert "mémoire procédurale" in output or "indisponible" in output

async def test_memory_help_in_tui() -> None:
    """``/memory`` affiche l'aide complète."""
    _tui, renderer = _make_tui()
    dispatcher = SlashDispatcher(_tui, registry=build_default_registry())
    await dispatcher.handle("/memory")
    output = "\n".join(renderer.rendered)
    assert "/memory procedural" in output
    assert "CLI only" in output


async def test_memory_stats_deprecated_in_tui() -> None:
    """``/memory stats`` affiche un warning + fonctionne."""
    _tui, renderer = _make_tui()
    dispatcher = SlashDispatcher(_tui, registry=build_default_registry())
    await dispatcher.handle("/memory stats")
    output = "\n".join(renderer.rendered)
    assert "déprécié" in output


async def test_memory_long_term_rejected_in_tui() -> None:
    """``/memory long-term stats`` est refusé."""
    _tui, renderer = _make_tui()
    dispatcher = SlashDispatcher(_tui, registry=build_default_registry())
    await dispatcher.handle("/memory long-term stats")
    output = "\n".join(renderer.rendered)
    assert "CLI only" in output


async def test_quit_works_in_tui() -> None:
    """``/quit`` fonctionne toujours (legacy)."""
    from unittest.mock import MagicMock
    _tui, _renderer = _make_tui()
    _tui.app = MagicMock()
    dispatcher = SlashDispatcher(_tui, registry=build_default_registry())
    await dispatcher.handle("/quit")
    _tui.app.exit.assert_called_once()
