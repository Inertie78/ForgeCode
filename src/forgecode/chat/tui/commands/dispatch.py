# chat/tui/commands/dispatch.py

"""Dispatch des slash-commands vers les handlers.

Étape 4b : priorité au registre unifié (``forgecode.commands``) avec
fallback sur les routes legacy pour les commandes non encore migrées.

Résolution (ADR-011) :
    1. ``registry.get(name)`` → si trouvé ET ``\"tui\" in transports``
    2. ``_legacy_routes.get(name)`` → routes historiques
    3. Message « commande inconnue »

En TUI, ``SystemExit`` est capturé et ignoré (ADR-012) : un handler
CLI peut signaler un échec par ``raise SystemExit(1)``, mais cela ne
doit pas tuer la session TUI.
"""

from __future__ import annotations

import asyncio
from typing import Any

from forgecode.chat.tui.commands.file_cmds import FileCommands
from forgecode.chat.tui.commands.memory_cmds import MemoryCommands
from forgecode.chat.tui.commands.model_cmds import ModelCommands
from forgecode.chat.tui.commands.sandbox_cmds import SandboxCommands
from forgecode.chat.tui.commands.system import SystemCommands
from forgecode.chat.tui.events.formatters import render_system
from forgecode.commands import Command, CommandRegistry
from forgecode.commands.adapters import TuiContext


class SlashDispatcher:
    """Route les entrées « /cmd args » vers les handlers.

    Priorité registre > legacy. Les handlers du registre reçoivent un
    ``TuiContext`` ; les handlers legacy sont des méthodes liées à
    ``tui``.
    """

    def __init__(
        self,
        tui: Any,
        registry: CommandRegistry | None = None,
    ) -> None:
        self.tui = tui
        self._registry = registry

        # Routes legacy (supprimées à l'Étape 6)
        self.system = SystemCommands(tui)
        self.model = ModelCommands(tui)
        on_run = getattr(tui, "_run_objective", None)
        self.files = FileCommands(tui, on_run=on_run)
        self.memory = MemoryCommands(tui)
        self.sandbox = SandboxCommands(tui)

        self._legacy_routes: dict[str, Any] = {
            "help": self.system.cmd_help,
            "status": self.system.cmd_status,
            "mode": self.system.cmd_mode,
            "budget": self.system.cmd_budget,
            "quit": self.system.cmd_quit,
            "exit": self.system.cmd_exit,
            "model": self.model.cmd_model,
            "files": self.files.cmd_files,
            "run": self.files.cmd_run,
            "memory": self.memory.cmd_memory,
            "sandbox": self.sandbox.cmd_sandbox,
        }

    async def handle(self, text: str) -> None:
        """Route ``text`` (préfixé ``/``) vers le handler approprié."""
        parts = text[1:].split(maxsplit=1)
        cmd_name = parts[0]
        arg = parts[1] if len(parts) > 1 else ""

        # 1. Registre en priorité (si transport compatible)
        if self._registry is not None:
            cmd = self._registry.get(cmd_name)
            if cmd is not None and "tui" in cmd.transports:
                await self._dispatch_registry(cmd, arg)
                return

        # 2. Fallback legacy
        handler = self._legacy_routes.get(cmd_name)
        if handler is not None:
            await self._dispatch_legacy(handler, arg)
            return

        # 3. Inconnue
        self.tui.append_rendered(render_system(
            f"commande inconnue : /{cmd_name} (tapez /help)"
        ))
        self.tui.app.invalidate()

    async def _dispatch_registry(self, cmd: Command, arg: str) -> None:
        """Exécute un handler du registre via ``TuiContext``."""
        renderer = getattr(self.tui, "_renderer", None)
        if renderer is None:
            self.tui.append_rendered(render_system(
                "erreur : renderer non initialisé (bug interne)"
            ))
            self.tui.app.invalidate()
            return

        ctx = TuiContext(renderer)
        try:
            result = cmd.handler(ctx, arg)
            if asyncio.iscoroutine(result):
                await result
        except SystemExit:
            # ADR-012 : en TUI, on ne tue pas le process.
            pass
        except Exception as exc:  # noqa: BLE001
            self.tui.append_rendered(render_system(f"erreur: {exc}"))
        self.tui.app.invalidate()

    async def _dispatch_legacy(self, handler: Any, arg: str) -> None:
        """Exécute un handler legacy (méthode liée à ``tui``)."""
        try:
            result = handler(arg)
            if asyncio.iscoroutine(result):
                await result
        except Exception as exc:  # noqa: BLE001
            self.tui.append_rendered(render_system(f"erreur: {exc}"))
        self.tui.app.invalidate()
