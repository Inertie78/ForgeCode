# cli/commands/__init__.py

"""Sous-commandes du CLI ForgeCode (legacy).

Seules les commandes non encore migrées au registre unifié sont
listées ici : benchmark, context-rank, init, memory, rank.
Les commandes migrées (chat, config, doctor, summary, version) ont
été supprimées de ce package (voir ``forgecode.commands``).
"""

from __future__ import annotations

from . import (
    benchmark,
    context_rank,
    init,
    memory,
    rank,
)

__all__ = [
    "benchmark",
    "context_rank",
    "init",
    "memory",
    "rank",
]
