# chat/tui/commands/dispatch.py

"""Dispatch des slash-commands vers les handlers."""
from __future__ import annotations

import asyncio
from typing import Any

from forgecode.chat.tui.commands.file_cmds import FileCommands
from forgecode.chat.tui.commands.memory_cmds import MemoryCommands
from forgecode.chat.tui.commands.model_cmds import ModelCommands
from forgecode.chat.tui.commands.sandbox_cmds import SandboxCommands
from forgecode.chat.tui.commands.system import SystemCommands
from forgecode.chat.tui.events.formatters import render_system


class SlashDispatcher:
    """Route les entrées « /cmd args » vers les handlers.

    Tous les handlers sont async. `handle()` await le résultat si
    c'est une coroutine, sinon l'exécute directement.
    """

    def __init__(self, tui: Any) -> None:
        self.tui = tui
        self.system = SystemCommands(tui)
        self.model = ModelCommands(tui)
        on_run = getattr(tui, "_run_objective", None)
        self.files = FileCommands(tui, on_run=on_run)
        self.memory = MemoryCommands(tui)
        self.sandbox = SandboxCommands(tui)

        self._routes: dict[str, Any] = {
            "help":     self.system.cmd_help,
            "status":   self.system.cmd_status,
            "mode":     self.system.cmd_mode,
            "budget":   self.system.cmd_budget,
            "quit":     self.system.cmd_quit,
            "exit":     self.system.cmd_exit,
            "model":    self.model.cmd_model,
            "files":    self.files.cmd_files,
            "run":      self.files.cmd_run,
            "memory":   self.memory.cmd_memory,
            "sandbox":  self.sandbox.cmd_sandbox,
        }

    async def handle(self, text: str) -> None:
        parts = text[1:].split(maxsplit=1)
        cmd = parts[0]
        arg = parts[1] if len(parts) > 1 else ""

        handler = self._routes.get(cmd)
        if handler is None:
            self.tui.append_rendered(render_system(
                f"commande inconnue : /{cmd} (tapez /help)"
            ))
            self.tui.app.invalidate()
            return
        try:
            result = handler(arg)
            if asyncio.iscoroutine(result):
                await result
        except Exception as exc:  # noqa: BLE001
            self.tui.append_rendered(render_system(f"erreur: {exc}"))
        self.tui.app.invalidate()
