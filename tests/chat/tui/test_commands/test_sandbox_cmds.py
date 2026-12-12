# tests/chat/tui/test_commands/test_sandbox_cmds.py

"""Tests des slash-commands /sandbox."""
from __future__ import annotations

import pytest

from forgecode.chat.tui.commands.sandbox_cmds import SandboxCommands


class TestSandbox:
    @pytest.mark.asyncio
    async def test_lists_permissions(self, fake_tui):
        cmds = SandboxCommands(fake_tui)
        await cmds.cmd_sandbox("")
        text = fake_tui.rendered_text()
        assert "Permissions sandbox" in text

    @pytest.mark.asyncio
    async def test_hint_about_config(self, fake_tui):
        cmds = SandboxCommands(fake_tui)
        await cmds.cmd_sandbox("")
        assert "config.toml" in fake_tui.rendered_text()

    @pytest.mark.asyncio
    async def test_import_error(self, fake_tui, monkeypatch):
        """Si forgecode.sandbox.permissions est absent, message d'erreur."""
        cmds = SandboxCommands(fake_tui)

        import builtins
        real_import = builtins.__import__

        def fake_import(name, *args, **kwargs):
            if name == "forgecode.sandbox.permissions":
                raise ImportError("no sandbox")
            return real_import(name, *args, **kwargs)

        monkeypatch.setattr(builtins, "__import__", fake_import)
        await cmds.cmd_sandbox("")
        assert "indisponible" in fake_tui.rendered_text()
