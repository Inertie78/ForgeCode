# commands/specs/mode.py

"""Manifeste de la commande ``mode``."""

from __future__ import annotations

from forgecode.commands.command import Command
from forgecode.commands.handlers.mode import mode_handler

COMMAND = Command(
    name="mode",
    summary="Change le mode (react|auto|autonomous)",
    transports=frozenset({"tui"}),
    handler=mode_handler,
)
