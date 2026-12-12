# tests/chat/tui/test_commands/test_system.py

"""Tests des commandes système."""
from __future__ import annotations

import pytest

from forgecode.chat.tui.commands.system import SystemCommands
from tests.chat.tui._fakes import FakeTUI


def _make_cmds(fake_tui: FakeTUI) -> SystemCommands:
    return SystemCommands(fake_tui)


@pytest.mark.asyncio
async def test_help_lists_commands(fake_tui: FakeTUI):
    cmds = _make_cmds(fake_tui)
    await cmds.cmd_help("")
    text = fake_tui.rendered_text()
    assert "/help" in text
    assert "/status" in text
    assert "/mode" in text
    assert "/run" in text


@pytest.mark.asyncio
async def test_status_shows_state(fake_tui: FakeTUI):
    fake_tui.state.mode = "autonomous"
    fake_tui.state.budget_used = 3
    fake_tui.state.budget_max = 10
    cmds = _make_cmds(fake_tui)
    await cmds.cmd_status("")
    text = fake_tui.rendered_text()
    assert "mode=autonomous" in text
    assert "budget=3/10" in text


@pytest.mark.asyncio
async def test_mode_valid(fake_tui: FakeTUI):
    cmds = _make_cmds(fake_tui)
    await cmds.cmd_mode("react")
    assert fake_tui.state.mode == "react"


@pytest.mark.asyncio
async def test_mode_invalid(fake_tui: FakeTUI):
    cmds = _make_cmds(fake_tui)
    await cmds.cmd_mode("foobar")
    text = fake_tui.rendered_text()
    assert "usage" in text.lower()
    assert fake_tui.state.mode == "autonomous"  # inchangé


@pytest.mark.asyncio
async def test_budget_valid(fake_tui: FakeTUI):
    cmds = _make_cmds(fake_tui)
    await cmds.cmd_budget("5")
    assert fake_tui.state.budget_max == 5


@pytest.mark.asyncio
async def test_budget_invalid(fake_tui: FakeTUI):
    cmds = _make_cmds(fake_tui)
    await cmds.cmd_budget("abc")
    text = fake_tui.rendered_text()
    assert "usage" in text.lower()
    assert fake_tui.state.budget_max == 10  # inchangé


@pytest.mark.asyncio
async def test_quit_calls_exit(fake_tui: FakeTUI):
    cmds = _make_cmds(fake_tui)
    await cmds.cmd_quit("")
    fake_tui.app.exit.assert_called_once()


@pytest.mark.asyncio
async def test_exit_calls_exit(fake_tui: FakeTUI):
    cmds = _make_cmds(fake_tui)
    await cmds.cmd_exit("")
    fake_tui.app.exit.assert_called_once()
