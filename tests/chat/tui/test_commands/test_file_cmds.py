# tests/chat/tui/test_commands/test_file_cmds.py

"""Tests des slash-commands /files et /run."""
from __future__ import annotations

from unittest.mock import AsyncMock

import pytest

from forgecode.chat.tui.commands.file_cmds import FileCommands


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------

@pytest.fixture
def workspace(tmp_path, monkeypatch):
    """Crée un workspace temporaire et force cwd = tmp_path."""
    ws = tmp_path / "workspace"
    ws.mkdir()
    (ws / "a.py").write_text("print(1)\n")
    (ws / "b.txt").write_text("hello\n")
    (ws / ".hidden").write_text("x")
    (ws / "sub").mkdir()
    (ws / "sub" / "c.py").write_text("print(3)\n")
    monkeypatch.chdir(tmp_path)
    return ws


# ---------------------------------------------------------------------------
# /files
# ---------------------------------------------------------------------------

class TestFiles:
    @pytest.mark.asyncio
    async def test_lists_files(self, fake_tui, workspace):
        cmds = FileCommands(fake_tui)
        await cmds.cmd_files("")
        text = fake_tui.rendered_text()
        assert "a.py" in text
        assert "b.txt" in text
        assert "sub/c.py" in text or "sub\\c.py" in text

    @pytest.mark.asyncio
    async def test_hidden_files_excluded(self, fake_tui, workspace):
        cmds = FileCommands(fake_tui)
        await cmds.cmd_files("")
        assert ".hidden" not in fake_tui.rendered_text()

    @pytest.mark.asyncio
    async def test_workspace_missing(self, fake_tui, tmp_path, monkeypatch):
        monkeypatch.chdir(tmp_path)
        cmds = FileCommands(fake_tui)
        await cmds.cmd_files("")
        assert "workspace introuvable" in fake_tui.rendered_text()

    @pytest.mark.asyncio
    async def test_empty_workspace(self, fake_tui, tmp_path, monkeypatch):
        (tmp_path / "workspace").mkdir()
        monkeypatch.chdir(tmp_path)
        cmds = FileCommands(fake_tui)
        await cmds.cmd_files("")
        assert "aucun fichier" in fake_tui.rendered_text()


# ---------------------------------------------------------------------------
# /run — garde-fou mode
# ---------------------------------------------------------------------------

class TestRunModeGuard:
    @pytest.mark.asyncio
    async def test_run_in_react_mode_rejected(self, fake_tui):
        fake_tui.state.mode = "react"
        on_run = AsyncMock()
        cmds = FileCommands(fake_tui, on_run=on_run)
        await cmds.cmd_run("do something")
        assert "autonomous" in fake_tui.rendered_text()
        on_run.assert_not_awaited()

    @pytest.mark.asyncio
    async def test_run_in_auto_mode_rejected(self, fake_tui):
        fake_tui.state.mode = "auto"
        on_run = AsyncMock()
        cmds = FileCommands(fake_tui, on_run=on_run)
        await cmds.cmd_run("x")
        assert "autonomous" in fake_tui.rendered_text()
        on_run.assert_not_awaited()


# ---------------------------------------------------------------------------
# /run — cas nominal
# ---------------------------------------------------------------------------

class TestRunNominal:
    @pytest.mark.asyncio
    async def test_run_in_autonomous_calls_callback(self, fake_tui):
        fake_tui.state.mode = "autonomous"
        on_run = AsyncMock()
        cmds = FileCommands(fake_tui, on_run=on_run)
        await cmds.cmd_run("corriger le bug")
        on_run.assert_awaited_once_with("corriger le bug")
        assert "lancement du run" in fake_tui.rendered_text()

    @pytest.mark.asyncio
    async def test_empty_objective_shows_usage(self, fake_tui):
        fake_tui.state.mode = "autonomous"
        on_run = AsyncMock()
        cmds = FileCommands(fake_tui, on_run=on_run)
        await cmds.cmd_run("   ")
        assert "usage" in fake_tui.rendered_text()
        on_run.assert_not_awaited()

    @pytest.mark.asyncio
    async def test_no_callback_shows_error(self, fake_tui):
        fake_tui.state.mode = "autonomous"
        cmds = FileCommands(fake_tui, on_run=None)
        await cmds.cmd_run("x")
        assert "callback non configuré" in fake_tui.rendered_text()

    @pytest.mark.asyncio
    async def test_callback_error_shown(self, fake_tui):
        fake_tui.state.mode = "autonomous"
        on_run = AsyncMock(side_effect=RuntimeError("boom"))
        cmds = FileCommands(fake_tui, on_run=on_run)
        await cmds.cmd_run("x")
        assert "erreur" in fake_tui.rendered_text()
