# chat/runtime/router.py

from __future__ import annotations

from typing import Awaitable, Callable, Any

from forgecode.chat.core.console import ForgeConsole
from ..commands.base import CLIContext
from ..commands.model_commands import ModelCommands
from ..commands.file_commands import FileCommands
from ..commands.chat_commands import ChatCommands
from ..commands.logs_commands import LogsCommands
from ..commands.system_commands import SystemCommands


SlashHandler = Callable[
    [list[str]],
    Awaitable[Any],
]


class CommandRouter:
    """
    Routeur principal des commandes ForgeCode.
    """

    def __init__(
        self,
        ctx: CLIContext,
    ) -> None:
        self.ctx = ctx

        if ctx.console is None:
            raise RuntimeError(
                "CommandRouter requires an initialized "
                "ForgeConsole"
            )

        self.console: ForgeConsole = ctx.console

        self.model = ModelCommands(ctx)
        self.files = FileCommands(ctx)
        self.chat = ChatCommands(ctx)
        self.logs = LogsCommands(ctx)
        self.system = SystemCommands(
            ctx,
            router=self,
        )

        # ==============================================================
        # COMMANDES SIMPLES
        # ==============================================================

        self.simple = {
            "/help": self.system.help,
            "/reset": self.system.reset,
            "/clear": self.system.clear,
            "/exit": self.system.exit,
            "/savechat": self.system.savechat,
            "/savelog": self.system.savelog,
            "/debug": self.system.debug,
        }

        # ==============================================================
        # COMMANDES MULTI-MOTS
        # ==============================================================

        async def _up(
            args: list[str],
        ):
            return await self.chat.up()

        async def _down(
            args: list[str],
        ):
            return await self.chat.down()

        async def _pageup(
            args: list[str],
        ):
            return await self.chat.pageup()

        async def _pagedown(
            args: list[str],
        ):
            return await self.chat.pagedown()

        async def _bottom(
            args: list[str],
        ):
            return await self.chat.bottom()

        async def _logup(
            args: list[str],
        ):
            return await self.logs.up()

        async def _logdown(
            args: list[str],
        ):
            return await self.logs.down()

        async def _logpageup(
            args: list[str],
        ):
            return await self.logs.pageup()

        async def _logpagedown(
            args: list[str],
        ):
            return await self.logs.pagedown()

        async def _auto(
            args: list[str],
        ):
            prompt = " ".join(args).strip()

            return await self.system.auto(
                prompt
            )

        self.multi = {
            "/model": self._model,
            "/loadfile": self._loadfile,
            "/files": self._files,

            "/up": _up,
            "/down": _down,
            "/pageup": _pageup,
            "/pagedown": _pagedown,
            "/bottom": _bottom,

            "/logup": _logup,
            "/logdown": _logdown,
            "/logpageup": _logpageup,
            "/logpagedown": _logpagedown,

            "/auto": _auto,
        }

    # ==================================================================
    # ROUTER
    # ==================================================================

    async def handle(
        self,
        raw: str,
    ) -> Any:
        """
        Route une commande complète.
        """

        if not isinstance(raw, str):
            return False

        raw = raw.strip()

        if not raw:
            return True

        parts = raw.split()

        cmd = parts[0]
        args = parts[1:]

        # --------------------------------------------------------------
        # SIMPLE
        # --------------------------------------------------------------

        handler = self.simple.get(cmd)

        if handler is not None:
            if args:
                return await handler(
                    " ".join(args)
                )

            return await handler()

        # --------------------------------------------------------------
        # MULTI
        # --------------------------------------------------------------

        handler = self.multi.get(cmd)

        if handler is not None:
            return await handler(args)

        # --------------------------------------------------------------
        # UNKNOWN
        # --------------------------------------------------------------

        self.console.warning(
            f"Unknown command: {cmd}"
        )

        return True

    # ==================================================================
    # MODEL
    # ==================================================================

    async def _model(
        self,
        args: list[str],
    ):
        if not args:
            self.console.info(
                "Usage: /model "
                "[list|use|auto|info|unload|reload|"
                "current|search|load|stats|profile]"
            )
            return True

        sub = args[0]

        mapping = {
            "list": self.model.list,
            "current": self.model.current,
            "auto": self.model.auto,
            "stats": self.model.stats,
            "profile": self.model.profile,
        }

        if sub in mapping:
            return await mapping[sub]()

        if sub in {
            "use",
            "unload",
            "reload",
            "search",
            "load",
        }:
            if len(args) < 2:
                self.console.error(
                    f"Usage: /model {sub} <name>"
                )
                return False

            return await getattr(
                self.model,
                sub,
            )(args[1])

        if sub == "info":
            name = (
                args[1]
                if len(args) > 1
                else None
            )

            return await self.model.info(
                name
            )

        self.console.error(
            "Commande inconnue pour /model"
        )

        return False

    # ==================================================================
    # LOAD FILE
    # ==================================================================

    async def _loadfile(
        self,
        args: list[str],
    ):
        if not args:
            self.console.error(
                "Usage: /loadfile <path>"
            )
            return False

        return await self.files.loadfile(
            args[0]
        )

    # ==================================================================
    # FILES
    # ==================================================================

    async def _files(
        self,
        args: list[str],
    ):
        return await self.files.files()
