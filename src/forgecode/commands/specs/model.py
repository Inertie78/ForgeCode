# commands/specs/model.py

"""Manifeste de la commande ``model``."""

from __future__ import annotations

from forgecode.commands.command import Command
from forgecode.commands.handlers.model import model_handler

COMMAND = Command(
    name="model",
    summary="Gestion des modèles LLM (list|current|use)",
    transports=frozenset({"tui"}),
    handler=model_handler,
)
