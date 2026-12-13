# commands/specs/version.py

"""Manifeste de la commande ``version``."""

from __future__ import annotations

from forgecode.commands.command import Command
from forgecode.commands.handlers.version import version_handler

COMMAND = Command(
    name="version",
    summary="Affiche la version de ForgeCode et de Python",
    transports=frozenset({"cli", "tui"}),
    handler=version_handler,
)
