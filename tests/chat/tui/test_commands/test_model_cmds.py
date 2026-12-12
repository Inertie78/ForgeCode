# tests/chat/tui/test_commands/test_model_cmds.py

"""Tests des slash-commands /model."""
from __future__ import annotations

from typing import Any
from unittest.mock import MagicMock

import pytest

from forgecode.chat.tui.commands.model_cmds import ModelCommands


# ---------------------------------------------------------------------------
# Fixtures locales
# ---------------------------------------------------------------------------

@pytest.fixture
def fake_manager() -> MagicMock:
    """Manager factice avec list_models / get_current / set_current."""
    mgr = MagicMock()
    mgr.list_models.return_value = ["qwen2.5-coder", "llama3.1:8b"]
    mgr.get_current.return_value = "qwen2.5-coder"
    return mgr


@pytest.fixture
def commands_with_manager(fake_tui, fake_manager) -> ModelCommands:
    """ModelCommands avec un manager déjà injecté (pas de chargement réel)."""
    cmds = ModelCommands(fake_tui)
    cmds._model_manager = fake_manager
    return cmds


# ---------------------------------------------------------------------------
# /model (sans sous-commande)
# ---------------------------------------------------------------------------

class TestModelDispatch:
    @pytest.mark.asyncio
    async def test_unknown_subcommand_shows_usage(self, fake_tui):
        cmds = ModelCommands(fake_tui)
        await cmds.cmd_model("bogus")
        assert "usage" in fake_tui.rendered_text()

    @pytest.mark.asyncio
    async def test_empty_arg_shows_usage(self, fake_tui):
        cmds = ModelCommands(fake_tui)
        await cmds.cmd_model("")
        assert "usage" in fake_tui.rendered_text()


# ---------------------------------------------------------------------------
# /model list
# ---------------------------------------------------------------------------

class TestModelList:
    @pytest.mark.asyncio
    async def test_lists_models(self, commands_with_manager, fake_tui):
        await commands_with_manager.cmd_model("list")
        text = fake_tui.rendered_text()
        assert "qwen2.5-coder" in text
        assert "llama3.1:8b" in text

    @pytest.mark.asyncio
    async def test_empty_list(self, fake_tui, fake_manager):
        fake_manager.list_models.return_value = []
        cmds = ModelCommands(fake_tui)
        cmds._model_manager = fake_manager
        await cmds.cmd_model("list")
        assert "aucun modèle" in fake_tui.rendered_text()

    @pytest.mark.asyncio
    async def test_manager_error(self, fake_tui, fake_manager):
        fake_manager.list_models.side_effect = RuntimeError("boom")
        cmds = ModelCommands(fake_tui)
        cmds._model_manager = fake_manager
        await cmds.cmd_model("list")
        assert "erreur" in fake_tui.rendered_text()


# ---------------------------------------------------------------------------
# /model current
# ---------------------------------------------------------------------------

class TestModelCurrent:
    @pytest.mark.asyncio
    async def test_shows_current(self, commands_with_manager, fake_tui):
        await commands_with_manager.cmd_model("current")
        assert "qwen2.5-coder" in fake_tui.rendered_text()

    @pytest.mark.asyncio
    async def test_no_current(self, fake_tui, fake_manager):
        fake_manager.get_current.return_value = None
        cmds = ModelCommands(fake_tui)
        cmds._model_manager = fake_manager
        await cmds.cmd_model("current")
        assert "(aucun)" in fake_tui.rendered_text()


# ---------------------------------------------------------------------------
# /model use
# ---------------------------------------------------------------------------

class TestModelUse:
    @pytest.mark.asyncio
    async def test_switches_model(self, commands_with_manager, fake_tui, fake_manager):
        await commands_with_manager.cmd_model("use llama3.1:8b")
        fake_manager.set_current.assert_called_once_with("llama3.1:8b")
        assert "llama3.1:8b" in fake_tui.rendered_text()

    @pytest.mark.asyncio
    async def test_missing_arg_shows_usage(self, commands_with_manager, fake_tui):
        await commands_with_manager.cmd_model("use")
        assert "usage" in fake_tui.rendered_text()
        assert "use <name>" in fake_tui.rendered_text()

    @pytest.mark.asyncio
    async def test_set_current_error(self, fake_tui, fake_manager):
        fake_manager.set_current.side_effect = ValueError("unknown model")
        cmds = ModelCommands(fake_tui)
        cmds._model_manager = fake_manager
        await cmds.cmd_model("use bogus")
        assert "erreur" in fake_tui.rendered_text()


# ---------------------------------------------------------------------------
# Manager indisponible
# ---------------------------------------------------------------------------

class TestManagerUnavailable:
    @pytest.mark.asyncio
    async def test_import_error_shows_message(self, fake_tui, monkeypatch):
        """Si load_models_from_config échoue, message d'erreur."""
        cmds = ModelCommands(fake_tui)

        def boom(*_a: Any, **_k: Any) -> None:
            raise ImportError("no bootstrap")

        monkeypatch.setattr(
            "forgecode.models.core.bootstrap.load_models_from_config", boom
        )
        await cmds.cmd_model("list")
        assert "indisponible" in fake_tui.rendered_text()
