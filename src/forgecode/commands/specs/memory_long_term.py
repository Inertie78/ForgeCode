# commands/specs/memory_long_term.py

"""Manifeste de la commande ``memory.long-term``."""

from __future__ import annotations

from forgecode.commands.command import Command
from forgecode.commands.handlers.memory_long_term import memory_long_term_handler

COMMAND = Command(
    name="memory.long-term",
    summary="Mémoire vectorielle long-terme (stats|search|prune|clear|download-model)",
    transports=frozenset({"cli"}),  # CLI only (ADR-019)
    handler=memory_long_term_handler,
    aliases=frozenset({"memory-lt"}),
)
