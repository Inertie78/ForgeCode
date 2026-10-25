# memory/__init__.py

"""Mémoire agentique (court-terme + long-terme).

Exports explicites via ``__all__`` (D-MGR-9). Pas de wildcard
implicite.
"""

from __future__ import annotations

from ..core.embedding import SentenceEmbedder
from .config import MemoryConfig, MemoryConfigError
from .manager import MemoryManager
from .retrieval import MemoryRetriever
from .short_term import ShortTermMemory
from .vector_store import SearchHit, VectorStore, is_chromadb_installed

__all__ = [
    "MemoryManager",
    "MemoryConfig",
    "MemoryConfigError",
    "ShortTermMemory",
    "SentenceEmbedder",
    "VectorStore",
    "MemoryRetriever",
    "SearchHit",
    "is_chromadb_installed",
]
