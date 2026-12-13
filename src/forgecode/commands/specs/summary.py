# commands/specs/summary.py

"""Manifeste de la commande ``summary``."""

from __future__ import annotations

from forgecode.commands.command import Command
from forgecode.commands.handlers.summary import summary_handler

COMMAND = Command(
    name="summary",
    summary="Génère un résumé déterministe du projet (--format, --output)",
    transports=frozenset({"cli"}),
    handler=summary_handler,
)
