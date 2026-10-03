# memory/manager.py

from __future__ import annotations
from .short_term import ShortTermMemory


class MemoryManager:
    """
    Gère la mémoire agentique courte durée.
    (Bloc 4 : pas de mémoire long terme)
    """

    def __init__(self) -> None:
        self.short_term = ShortTermMemory()

    def get_memory(self):
        return self.short_term
