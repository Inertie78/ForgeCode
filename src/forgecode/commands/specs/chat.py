# commands/specs/chat.py

"""Manifeste de la commande ``chat`` (construit dynamiquement).

Le handler est créé par ``make_chat_handler(launch_tui)`` dans
``build_default_registry()`` (ADR-027). Pas de ``COMMAND`` fixe ici.
"""

from __future__ import annotations

from collections.abc import Callable

from forgecode.commands.command import Command
from forgecode.commands.context import CommandContext
from forgecode.commands.handlers.chat import make_chat_handler


def build_command(
    launch_tui: Callable[[], None],
) -> Command:
    """Construit la commande ``chat`` avec ``launch_tui`` injecté."""
    handler: Callable[[CommandContext, str], None] = make_chat_handler(launch_tui)
    return Command(
        name="chat",
        summary="Lance la TUI ForgeCode",
        transports=frozenset({"cli"}),
        handler=handler,
    )
