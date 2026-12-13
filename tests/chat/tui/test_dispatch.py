# tests/chat/tui/test_dispatch.py

"""Tests du SlashDispatcher (routing legacy).

Ne teste QUE les commandes encore legacy (help, files, run, quit).
Les commandes migrées (status, mode, budget, version, config,
sandbox, doctor) sont testées dans :
- tests/commands/handlers/test_*.py (handlers isolés)
- tests/chat/tui/test_dispatcher_registry.py (registre)
- tests/chat/tui/test_smoke_migrated.py (fumée)
"""
from __future__ import annotations

import pytest

from forgecode.chat.tui.commands.dispatch import SlashDispatcher
from tests.chat.tui._fakes import FakeTUI


def _make_dispatcher(fake_tui: FakeTUI) -> SlashDispatcher:
    # ChatTUI._run_objective n'existe pas sur FakeTUI → callback None
    return SlashDispatcher(fake_tui)


@pytest.mark.asyncio
async def test_dispatch_help(fake_tui: FakeTUI):
    d = _make_dispatcher(fake_tui)
    await d.handle("/help")
    text = fake_tui.rendered_text()
    assert "Commandes disponibles" in text


@pytest.mark.asyncio
async def test_dispatch_unknown(fake_tui: FakeTUI):
    d = _make_dispatcher(fake_tui)
    await d.handle("/unknown")
    text = fake_tui.rendered_text()
    assert "commande inconnue" in text


@pytest.mark.asyncio
async def test_dispatch_files(fake_tui: FakeTUI):
    d = _make_dispatcher(fake_tui)
    await d.handle("/files")
    text = fake_tui.rendered_text()
    # "workspace introuvable" OU "Fichiers du workspace"
    assert "workspace" in text.lower() or "Fichiers" in text


@pytest.mark.asyncio
async def test_dispatch_run_no_callback(fake_tui: FakeTUI):
    d = _make_dispatcher(fake_tui)
    await d.handle("/run create test.txt")
    text = fake_tui.rendered_text()
    # callback None → "indisponible" OU mode != autonomous → "autonomous"
    assert "indisponible" in text or "autonomous" in text
