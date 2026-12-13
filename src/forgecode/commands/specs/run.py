# commands/specs/run.py

"""Manifeste de la commande ``run``."""

from __future__ import annotations

from forgecode.commands.command import Command
from forgecode.commands.handlers.run import run_handler

COMMAND = Command(
    name="run",
    summary="Lance un run autonome (TUI only)",
    transports=frozenset({"tui"}),
    handler=run_handler,
)
