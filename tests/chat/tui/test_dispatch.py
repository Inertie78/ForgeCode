# tests/chat/tui/test_dispatch.py

"""Tests du SlashDispatcher (routing legacy).

Ne teste QUE les commandes encore legacy (help, quit, exit, memory,
sandbox). Les commandes migrées (status, mode, budget, files, run,
model, version, config, sandbox, doctor) sont testées dans :
- tests/commands/handlers/test_*.py (handlers isolés)
- tests/chat/tui/test_dispatcher_registry.py (registre)
- tests/chat/tui/test_smoke_migrated.py (fumée)
"""
from __future__ import annotations

import pytest

from forgecode.chat.tui.commands.dispatch import SlashDispatcher
from tests.chat.tui._fakes import FakeTUI


def _make_dispatcher(fake_tui: FakeTUI) -> SlashDispatcher:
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
