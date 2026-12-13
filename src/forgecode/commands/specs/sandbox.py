# commands/specs/sandbox.py

"""Manifeste de la commande ``sandbox``."""

from __future__ import annotations

from forgecode.commands.command import Command
from forgecode.commands.handlers.sandbox import sandbox_handler

COMMAND = Command(
    name="sandbox",
    summary="Affiche les permissions sandbox",
    transports=frozenset({"cli", "tui"}),
    handler=sandbox_handler,
)
