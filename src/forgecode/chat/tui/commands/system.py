# chat/tui/commands/system.py

"""Slash-commands système : /quit, /exit.

Les autres commandes système (/help, /status, /mode, /budget) ont été
migrées au registre unifié (``forgecode.commands``). Seules /quit et
/exit restent ici (actions de session, pas des commandes
transport-agnostiques).
"""

from __future__ import annotations

from typing import Any


class SystemCommands:
    """Commandes de session (quit/exit)."""

    def __init__(self, tui: Any) -> None:
        self.tui = tui

    async def cmd_quit(self, _arg: str) -> None:
        """Quitte la TUI."""
        self.tui.app.exit()

    async def cmd_exit(self, _arg: str) -> None:
        """Alias de /quit."""
        self.tui.app.exit()
