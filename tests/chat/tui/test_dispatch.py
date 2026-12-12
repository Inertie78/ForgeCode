# tests/chat/tui/test_dispatch.py

"""Tests du SlashDispatcher (routing)."""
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
async def test_dispatch_status(fake_tui: FakeTUI):
    d = _make_dispatcher(fake_tui)
    await d.handle("/status")
    text = fake_tui.rendered_text()
    assert "mode=" in text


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
async def test_dispatch_budget(fake_tui: FakeTUI):
    d = _make_dispatcher(fake_tui)
    await d.handle("/budget 5")
    assert fake_tui.state.budget_max == 5


@pytest.mark.asyncio
async def test_dispatch_mode_valid(fake_tui: FakeTUI):
    d = _make_dispatcher(fake_tui)
    await d.handle("/mode react")
    assert fake_tui.state.mode == "react"


@pytest.mark.asyncio
async def test_dispatch_mode_invalid(fake_tui: FakeTUI):
    d = _make_dispatcher(fake_tui)
    await d.handle("/mode foobar")
    text = fake_tui.rendered_text()
    assert "usage" in text.lower()


@pytest.mark.asyncio
async def test_dispatch_run_no_callback(fake_tui: FakeTUI):
    d = _make_dispatcher(fake_tui)
    await d.handle("/run create test.txt")
    text = fake_tui.rendered_text()
    # callback None → "indisponible" OU mode != autonomous → "autonomous"
    assert "indisponible" in text or "autonomous" in text
