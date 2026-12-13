# commands/specs/budget.py

"""Manifeste de la commande ``budget``."""

from __future__ import annotations

from forgecode.commands.command import Command
from forgecode.commands.handlers.budget import budget_handler

COMMAND = Command(
    name="budget",
    summary="Change le budget max d'itérations",
    transports=frozenset({"tui"}),
    handler=budget_handler,
)
