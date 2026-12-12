# tests/chat/tui/test_commands/test_memory_cmds.py

"""Tests des slash-commands /memory."""
from __future__ import annotations

from dataclasses import dataclass
from unittest.mock import AsyncMock, MagicMock

import pytest

from forgecode.chat.tui.commands.memory_cmds import MemoryCommands


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------

@dataclass
class _FakeRecord:
    objective: str
    outcome: str
    files_touched: list[str]
    timestamp: str


@pytest.fixture
def fake_memory() -> MagicMock:
    mem = MagicMock()
    mem.stats = AsyncMock(return_value={"total": 3, "corrupted_seen": 0})
    mem.forget = AsyncMock(return_value=None)
    mem.get = AsyncMock(return_value=_FakeRecord(
        objective="obj-1",
        outcome="success",
        files_touched=["a.py", "b.py"],
        timestamp="2026-12-12T10:00:00",
    ))
    return mem


@pytest.fixture
def commands_with_memory(fake_tui, fake_memory) -> MemoryCommands:
    cmds = MemoryCommands(fake_tui)
    cmds._memory = fake_memory
    return cmds


# ---------------------------------------------------------------------------
# /memory (dispatch)
# ---------------------------------------------------------------------------

class TestMemoryDispatch:
    @pytest.mark.asyncio
    async def test_unknown_subcommand_shows_usage(self, fake_tui):
        cmds = MemoryCommands(fake_tui)
        await cmds.cmd_memory("bogus")
        assert "usage" in fake_tui.rendered_text()


# ---------------------------------------------------------------------------
# /memory stats
# ---------------------------------------------------------------------------

class TestMemoryStats:
    @pytest.mark.asyncio
    async def test_stats_shows_counts(self, commands_with_memory, fake_tui):
        await commands_with_memory.cmd_memory("stats")
        text = fake_tui.rendered_text()
        assert "3 record" in text
        assert "0 corrompu" in text

    @pytest.mark.asyncio
    async def test_stats_error(self, fake_tui, fake_memory):
        fake_memory.stats = AsyncMock(side_effect=RuntimeError("boom"))
        cmds = MemoryCommands(fake_tui)
        cmds._memory = fake_memory
        await cmds.cmd_memory("stats")
        assert "erreur" in fake_tui.rendered_text()


# ---------------------------------------------------------------------------
# /memory forget
# ---------------------------------------------------------------------------

class TestMemoryForget:
    @pytest.mark.asyncio
    async def test_forget_calls_memory(self, commands_with_memory, fake_tui, fake_memory):
        await commands_with_memory.cmd_memory("forget rec-42")
        fake_memory.forget.assert_awaited_once_with("rec-42")
        assert "rec-42" in fake_tui.rendered_text()

    @pytest.mark.asyncio
    async def test_forget_without_id_shows_usage(self, commands_with_memory, fake_tui):
        await commands_with_memory.cmd_memory("forget")
        assert "usage" in fake_tui.rendered_text()


# ---------------------------------------------------------------------------
# /memory show
# ---------------------------------------------------------------------------

class TestMemoryShow:
    @pytest.mark.asyncio
    async def test_show_displays_record(self, commands_with_memory, fake_tui):
        await commands_with_memory.cmd_memory("show rec-1")
        text = fake_tui.rendered_text()
        assert "obj-1" in text
        assert "success" in text
        assert "2" in text  # len(files_touched)

    @pytest.mark.asyncio
    async def test_show_not_found(self, fake_tui, fake_memory):
        fake_memory.get = AsyncMock(return_value=None)
        cmds = MemoryCommands(fake_tui)
        cmds._memory = fake_memory
        await cmds.cmd_memory("show missing")
        assert "introuvable" in fake_tui.rendered_text()

    @pytest.mark.asyncio
    async def test_show_without_id_shows_usage(self, commands_with_memory, fake_tui):
        await commands_with_memory.cmd_memory("show")
        assert "usage" in fake_tui.rendered_text()
