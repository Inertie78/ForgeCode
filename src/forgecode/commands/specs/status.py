# commands/specs/status.py

"""Manifeste de la commande ``status``."""

from __future__ import annotations

from forgecode.commands.command import Command
from forgecode.commands.handlers.status import status_handler

COMMAND = Command(
    name="status",
    summary="État actuel de la session",
    transports=frozenset({"tui"}),
    handler=status_handler,
)
