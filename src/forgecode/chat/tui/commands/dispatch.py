# chat/tui/commands/dispatch.py

"""Dispatch des slash-commands vers les handlers.

Étape 4b : priorité au registre unifié (``forgecode.commands``) avec
fallback sur les routes legacy pour les commandes non encore migrées.

Étape 5c.3 : routage spécial ``/memory`` (aide, dépréciation, refus CLI).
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
    """Route les entrées « /cmd args » vers les handlers."""

    def __init__(
        self,
        tui: Any,
        registry: CommandRegistry | None = None,
    ) -> None:
        self.tui = tui
        self._registry = registry

        self.system = SystemCommands(tui)
        self.model = ModelCommands(tui)
        on_run = getattr(tui, "_run_objective", None)
        self.files = FileCommands(tui, on_run=on_run)
        self.memory = MemoryCommands(tui)
        self.sandbox = SandboxCommands(tui)

        self._legacy_routes: dict[str, Any] = {
            "help": self.system.cmd_help,
            "quit": self.system.cmd_quit,
            "exit": self.system.cmd_exit,
            "sandbox": self.sandbox.cmd_sandbox,
        }

    async def handle(self, text: str) -> None:
        """Route ``text`` (préfixé ``/``) vers le handler approprié."""
        parts = text[1:].split(maxsplit=1)
        cmd_name = parts[0]
        arg = parts[1] if len(parts) > 1 else ""

        # Routage spécial /memory (5c.3)
        if cmd_name == "memory":
            await self._dispatch_memory(arg)
            return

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

    async def _dispatch_memory(self, arg: str) -> None:
        """Routage spécial ``/memory`` (ADR-020)."""
        renderer = getattr(self.tui, "_renderer", None)
        if renderer is None:
            self.tui.append_rendered(render_system(
                "erreur : renderer non initialisé (bug interne)"
            ))
            self.tui.app.invalidate()
            return

        ctx = TuiContext(renderer)
        parts = arg.split(maxsplit=1)
        sub = parts[0] if parts else ""
        rest = parts[1] if len(parts) > 1 else ""

        if not sub:
            ctx.render(
                "Commandes mémoire :\n"
                "  /memory procedural stats         Stats procédurales\n"
                "  /memory procedural forget <id>   Oublier un record\n"
                "  /memory procedural show <id>     Détail d'un record\n"
                "  (mémoire long-terme : CLI only — utilisez 'forge memory long-term ...')"
            )
            self.tui.app.invalidate()
            return

        if sub in ("stats", "forget", "show"):
            ctx.render(
                f"/memory {sub} est déprécié. "
                f"Utilisez /memory procedural {sub} {rest}".rstrip()
            )
            await self._dispatch_subcommand(
                "memory.procedural", f"{sub} {rest}".strip()
            )
            return

        if sub == "procedural":
            await self._dispatch_subcommand("memory.procedural", rest)
            return

        if sub in ("long-term", "lt"):
            ctx.render(
                "/memory long-term est CLI only. "
                "Utilisez 'forge memory long-term ...' en ligne de commande."
            )
            self.tui.app.invalidate()
            return

        if sub == "search":
            ctx.render(
                "/memory search est CLI only. "
                "Utilisez 'forge memory long-term search <query>' en CLI."
            )
            self.tui.app.invalidate()
            return

        ctx.render(f"sous-commande mémoire inconnue : {sub}")
        self.tui.app.invalidate()

    async def _dispatch_subcommand(self, cmd_name: str, arg: str) -> None:
        """Dispatch une commande qualifiée du registre."""
        if self._registry is None:
            self.tui.append_rendered(render_system(
                "erreur : registre non initialisé (bug interne)"
            ))
            self.tui.app.invalidate()
            return
        cmd = self._registry.get(cmd_name)
        if cmd is None or "tui" not in cmd.transports:
            self.tui.append_rendered(render_system(
                f"commande indisponible en TUI : {cmd_name}"
            ))
            self.tui.app.invalidate()
            return
        await self._dispatch_registry(cmd, arg)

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
