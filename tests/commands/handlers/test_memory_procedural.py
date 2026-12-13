# tests/commands/handlers/test_memory_procedural.py

"""Tests du handler memory.procedural (TUI only)."""

from __future__ import annotations

from unittest.mock import AsyncMock, MagicMock, patch

from forgecode.chat.tui.layout.status_bar import UIState
from forgecode.commands.adapters import TuiContext
from forgecode.commands.handlers.memory_procedural import (
    memory_procedural_handler,
)


class _FakeRenderer:
    def __init__(self) -> None:
        self._state = UIState()
        self.rendered: list[str] = []

    @property
    def state(self) -> UIState:
        return self._state

    def render(self, text: str) -> None:
        self.rendered.append(text)

    async def confirm(self, prompt: str) -> bool:
        return True

    async def run_objective(self, objective: str, mode: str) -> None:
        return None


def _ctx() -> tuple[TuiContext, _FakeRenderer]:
    renderer = _FakeRenderer()
    return TuiContext(renderer), renderer


async def test_memory_usage() -> None:
    ctx, renderer = _ctx()
    await memory_procedural_handler(ctx, "")
    assert "usage: /memory procedural" in renderer.rendered[0]


async def test_memory_stats_unavailable() -> None:
    """Sans module mémoire, message d'indisponibilité."""
    ctx, _ = _ctx()
    with patch(
        "forgecode.commands.handlers.memory_procedural._get_memory",
        new=AsyncMock(return_value=None),
    ):
        await memory_procedural_handler(ctx, "stats")
    # Rien à vérifier de plus (pas de crash)


async def test_memory_stats_ok() -> None:
    """Avec stats mockées, affiche les compteurs."""
    mock_mem = MagicMock()
    mock_mem.stats = AsyncMock(return_value={"total": 12, "corrupted_seen": 1})
    ctx, renderer = _ctx()
    with patch(
        "forgecode.commands.handlers.memory_procedural._get_memory",
        new=AsyncMock(return_value=mock_mem),
    ):
        await memory_procedural_handler(ctx, "stats")
    output = "\n".join(renderer.rendered)
    assert "12 record(s)" in output
    assert "1 corrompu(s)" in output


async def test_memory_forget_no_id() -> None:
    ctx, renderer = _ctx()
    await memory_procedural_handler(ctx, "forget")
    assert "usage:" in renderer.rendered[0]


async def test_memory_forget_ok() -> None:
    mock_mem = MagicMock()
    mock_mem.forget = AsyncMock()
    ctx, renderer = _ctx()
    with patch(
        "forgecode.commands.handlers.memory_procedural._get_memory",
        new=AsyncMock(return_value=mock_mem),
    ):
        await memory_procedural_handler(ctx, "forget abc-123")
    assert any("supprimé" in line for line in renderer.rendered)
    mock_mem.forget.assert_awaited_once_with("abc-123")


async def test_memory_show_no_id() -> None:
    ctx, renderer = _ctx()
    await memory_procedural_handler(ctx, "show")
    assert "usage:" in renderer.rendered[0]


async def test_memory_show_not_found() -> None:
    mock_mem = MagicMock()
    mock_mem.get = AsyncMock(return_value=None)
    ctx, renderer = _ctx()
    with patch(
        "forgecode.commands.handlers.memory_procedural._get_memory",
        new=AsyncMock(return_value=mock_mem),
    ):
        await memory_procedural_handler(ctx, "show abc-123")
    assert any("introuvable" in line for line in renderer.rendered)


async def test_memory_show_ok() -> None:
    class _Record:
        objective = "create hello.txt"
        outcome = "success"
        files_touched = ["hello.txt"]
        timestamp = "2026-12-13T09:00:00Z"

    mock_mem = MagicMock()
    mock_mem.get = AsyncMock(return_value=_Record())
    ctx, renderer = _ctx()
    with patch(
        "forgecode.commands.handlers.memory_procedural._get_memory",
        new=AsyncMock(return_value=mock_mem),
    ):
        await memory_procedural_handler(ctx, "show abc-123")
    output = "\n".join(renderer.rendered)
    assert "abc-123" in output
    assert "create hello.txt" in output
    assert "success" in output
