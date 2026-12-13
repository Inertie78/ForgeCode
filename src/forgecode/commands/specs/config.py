# commands/specs/config.py

"""Manifeste de la commande ``config``."""

from __future__ import annotations

from forgecode.commands.command import Command
from forgecode.commands.handlers.config import config_handler

COMMAND = Command(
    name="config",
    summary="Affiche la configuration active (--json pour JSON)",
    transports=frozenset({"cli", "tui"}),
    handler=config_handler,
)
