# tests/memory/test_manager.py

"""Tests de MemoryManager (chantier 4 du bloc 7).

Aucune dépendance à ChromaDB, sentence-transformers, GPU, disque.
Tout est injecté (L1).
"""

from __future__ import annotations

import logging
from typing import Any
from unittest.mock import patch

import numpy as np
import pytest

from forgecode.memory.config import MemoryConfig
from forgecode.memory.manager import MemoryManager
from forgecode.memory.retrieval import MemoryRetriever
from forgecode.memory.short_term import ShortTermMemory


# ----------------------------------------------------------------------
# FAKES
# ----------------------------------------------------------------------


class FakeEmbedder:
    """Embedder déterministe minimal."""

    def __init__(self, *, available: bool = True) -> None:
        self._available = available

    def is_available(self) -> bool:
        return self._available

    def embed(self, texts: list[str]) -> np.ndarray:
        return np.stack(
            [np.ones(4, dtype=np.float32) for _ in texts]
        )


class FakeStore:
    """Store minimal en mémoire."""

    def __init__(self, *, available: bool = True) -> None:
        self._available = available
        self._items: dict[str, tuple[np.ndarray, dict[str, Any]]] = {}

    def is_available(self) -> bool:
        return self._available

    def add(self, id: str, vector: np.ndarray, metadata: dict) -> None:  # pylint: disable=redefined-builtin
        self._items[id] = (vector, metadata)

    def delete(self, id: str) -> None:  # pylint: disable=redefined-builtin
        self._items.pop(id, None)

    def clear(self) -> None:
        self._items.clear()

    def count(self) -> int:
        return len(self._items)

    def list_ids(self) -> list[tuple[str, dict[str, Any]]]:
        return [(i, meta) for i, (_, meta) in self._items.items()]

    def search(self, vector: np.ndarray, top_k: int = 5):
        return []


def _make_retriever() -> MemoryRetriever:
    return MemoryRetriever(embedder=FakeEmbedder(), store=FakeStore())


# ----------------------------------------------------------------------
# RÉTROCOMPAT (D-MGR-1)
# ----------------------------------------------------------------------


def test_default_manager_has_no_long_term() -> None:
    """``MemoryManager()`` sans config : long-terme ``None``."""
    manager = MemoryManager()
    assert manager.long_term is None
    assert isinstance(manager.short_term, ShortTermMemory)


def test_get_memory_unchanged() -> None:
    """API bloc 4 inchangée."""
    manager = MemoryManager()
    mem = manager.get_memory()
    assert isinstance(mem, ShortTermMemory)


# ----------------------------------------------------------------------
# INJECTION (D-MGR-3)
# ----------------------------------------------------------------------


def test_injected_retriever_used() -> None:
    """Retriever injecté → ``long_term`` non-None."""
    retriever = _make_retriever()
    manager = MemoryManager(retriever=retriever)
    assert manager.long_term is retriever


def test_injected_short_term_used() -> None:
    st = ShortTermMemory()
    manager = MemoryManager(short_term=st)
    assert manager.short_term is st


# ----------------------------------------------------------------------
# CONSTRUCTION AUTO (D-MGR-2)
# ----------------------------------------------------------------------


def test_auto_retriever_when_deps_available() -> None:
    """``config`` fourni + deps présentes → retriever construit."""
    with patch(
        "forgecode.memory.manager.SentenceEmbedder"
    ) as mock_embedder_cls, patch(
        "forgecode.memory.manager.VectorStore"
    ) as mock_store_cls:
        mock_embedder_cls.return_value.is_available.return_value = True
        mock_store_cls.return_value.is_available.return_value = True

        manager = MemoryManager(config=MemoryConfig())

        assert manager.long_term is not None
        mock_embedder_cls.assert_called_once()
        mock_store_cls.assert_called_once()


def test_auto_retriever_none_when_embedder_unavailable(
    caplog: pytest.LogCaptureFixture,
) -> None:
    """Embedder indisponible → ``long_term is None`` + WARNING."""
    with patch(
        "forgecode.memory.manager.SentenceEmbedder"
    ) as mock_embedder_cls, patch(
        "forgecode.memory.manager.VectorStore"
    ) as mock_store_cls:
        mock_embedder_cls.return_value.is_available.return_value = False
        mock_store_cls.return_value.is_available.return_value = True

        with caplog.at_level(logging.WARNING):
            manager = MemoryManager(config=MemoryConfig())

        assert manager.long_term is None
        assert any("SentenceEmbedder" in r.message for r in caplog.records)


def test_auto_retriever_none_when_store_unavailable(
    caplog: pytest.LogCaptureFixture,
) -> None:
    """Store indisponible → ``long_term is None`` + WARNING."""
    with patch(
        "forgecode.memory.manager.SentenceEmbedder"
    ) as mock_embedder_cls, patch(
        "forgecode.memory.manager.VectorStore"
    ) as mock_store_cls:
        mock_embedder_cls.return_value.is_available.return_value = True
        mock_store_cls.return_value.is_available.return_value = False

        with caplog.at_level(logging.WARNING):
            manager = MemoryManager(config=MemoryConfig())

        assert manager.long_term is None
        assert any("VectorStore" in r.message for r in caplog.records)


# ----------------------------------------------------------------------
# REMEMBER_LONG_TERM (D-MGR-4)
# ----------------------------------------------------------------------


def test_remember_long_term_with_retriever() -> None:
    retriever = _make_retriever()
    manager = MemoryManager(retriever=retriever)
    doc_id = manager.remember_long_term("hello", {"k": "v"})
    assert isinstance(doc_id, str)
    assert retriever.count() == 1


def test_remember_long_term_returns_none_when_unavailable(
    caplog: pytest.LogCaptureFixture,
) -> None:
    """Sans retriever → ``None`` + WARNING unique."""
    manager = MemoryManager()

    with caplog.at_level(logging.WARNING):
        first = manager.remember_long_term("a", {})
        second = manager.remember_long_term("b", {})

    assert first is None
    assert second is None
    warnings = [r for r in caplog.records if r.levelno == logging.WARNING]
    assert len(warnings) == 1


# ----------------------------------------------------------------------
# PROPERTY (D-MGR-5)
# ----------------------------------------------------------------------


def test_long_term_is_property_not_settable() -> None:
    manager = MemoryManager()
    with pytest.raises(AttributeError):
        manager.long_term = None  # type: ignore[misc]
