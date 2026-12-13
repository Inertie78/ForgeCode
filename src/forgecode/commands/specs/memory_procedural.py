# commands/specs/memory_procedural.py

"""Manifeste de la commande ``memory.procedural``."""

from __future__ import annotations

from forgecode.commands.command import Command
from forgecode.commands.handlers.memory_procedural import (
    memory_procedural_handler,
)

COMMAND = Command(
    name="memory.procedural",
    summary="Mémoire procédurale (stats|forget|show)",
    transports=frozenset({"tui"}),  # TUI only (ADR-018)
    handler=memory_procedural_handler,
    aliases=frozenset({"memory-proc"}),
)
