# commands/specs/help_command.py

"""Manifeste de la commande ``help``."""

from __future__ import annotations

from forgecode.commands.command import Command
from forgecode.commands.handlers.help_command import help_handler

COMMAND = Command(
    name="help",
    summary="Affiche la liste des commandes",
    transports=frozenset({"cli", "tui"}),
    handler=help_handler,
    aliases=frozenset({"?", "h"}),
)
