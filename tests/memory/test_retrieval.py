# tests/memory/test_retrieval.py

"""Tests de MemoryRetriever (chantier 3 du bloc 7).

Fake client + fake embedder en mémoire (L1 : pas de ChromaDB, pas de
sentence-transformers, pas de GPU, pas de disque).
"""

from __future__ import annotations

import hashlib
from pathlib import Path
from typing import Any

import numpy as np
import pytest

from forgecode.memory.config import MemoryConfig
from forgecode.memory.retrieval import MemoryRetriever
from forgecode.memory.vector_store import SearchHit, VectorStore


# ----------------------------------------------------------------------
# FAKES
# ----------------------------------------------------------------------

_DIM = 8


def _hash_vector(text: str) -> np.ndarray:
    """Vecteur déterministe (8D, normalisé) dérivé de ``text``.

    Même texte → même vecteur (donc cosinus 1.0). Textes différents →
    vecteurs différents (avec très forte probabilité).
    """
    digest = hashlib.sha256(text.encode("utf-8")).digest()[:8]
    seed = int.from_bytes(digest, "big")
    rng = np.random.default_rng(seed)
    v = rng.normal(size=_DIM).astype(np.float32)
    return v / (np.linalg.norm(v) or 1.0)


class FakeEmbedder:
    """Embedder déterministe basé sur un hash du texte."""

    def __init__(self, *, available: bool = True) -> None:
        self._available = available
        self.embed_calls: list[list[str]] = []

    def is_available(self) -> bool:
        return self._available

    def embed(self, texts: list[str]) -> np.ndarray:
        self.embed_calls.append(list(texts))
        if not self._available:
            raise RuntimeError("FakeEmbedder is unavailable")
        return np.stack([_hash_vector(t) for t in texts])


class FakeCollection:
    """Collection Chroma-like en mémoire (cosinus)."""

    def __init__(self, name: str) -> None:
        self.name = name
        self._items: dict[str, tuple[list[float], dict[str, Any]]] = {}

    def upsert(
        self,
        *,
        ids: list[str],
        embeddings: list[list[float]],
        metadatas: list[dict[str, Any]],
    ) -> None:
        for item_id, emb, meta in zip(ids, embeddings, metadatas):
            self._items[item_id] = (emb, meta)

    def delete(self, *, ids: list[str]) -> None:
        for item_id in ids:
            self._items.pop(item_id, None)

    def query(
        self,
        *,
        query_embeddings: list[list[float]],
        n_results: int,
    ) -> dict[str, Any]:
        if not self._items:
            return {"ids": [[]], "distances": [[]], "metadatas": [[]]}

        query = np.asarray(query_embeddings[0], dtype=np.float32)
        qnorm = np.linalg.norm(query) or 1.0
        qn = query / qnorm

        scored: list[tuple[str, float, dict[str, Any]]] = []
        for item_id, (emb, meta) in self._items.items():
            v = np.asarray(emb, dtype=np.float32)
            vn = np.linalg.norm(v) or 1.0
            cos = float(np.dot(qn, v / vn))
            scored.append((item_id, 1.0 - cos, meta))
        scored.sort(key=lambda x: x[1])
        top = scored[:n_results]
        return {
            "ids": [[i for i, _, _ in top]],
            "distances": [[d for _, d, _ in top]],
            "metadatas": [[m for _, _, m in top]],
        }

    def get(
        self,
        *,
        ids: list[str],
        include: list[str] | None = None,
    ) -> dict[str, Any]:
        found_ids, found_metas = [], []
        for item_id in ids:
            if item_id in self._items:
                found_ids.append(item_id)
                found_metas.append(self._items[item_id][1])
        return {
            "ids": found_ids,
            "metadatas": found_metas if found_metas else [],
        }

    def count(self) -> int:
        return len(self._items)


class FakeClient:
    """Client Chroma-like en mémoire."""

    def __init__(self) -> None:
        self._collections: dict[str, FakeCollection] = {}

    def get_or_create_collection(
        self,
        *,
        name: str,
        metadata: dict[str, Any] | None = None,
    ) -> FakeCollection:
        if name not in self._collections:
            self._collections[name] = FakeCollection(name)
        return self._collections[name]

    def delete_collection(self, *, name: str) -> None:
        if name in self._collections:
            del self._collections[name]
        else:
            raise ValueError(f"Collection {name!r} does not exist.")


# ----------------------------------------------------------------------
# FIXTURES
# ----------------------------------------------------------------------


@pytest.fixture()
def fake_store() -> VectorStore:
    return VectorStore(
        config=MemoryConfig(vector_store_path=Path("/tmp/fake-retrieval")),
        client_factory=lambda _p: FakeClient(),
    )


@pytest.fixture()
def fake_embedder() -> FakeEmbedder:
    return FakeEmbedder()


@pytest.fixture()
def retriever(
    fake_embedder: FakeEmbedder,
    fake_store: VectorStore,
) -> MemoryRetriever:
    return MemoryRetriever(embedder=fake_embedder, store=fake_store)


# ----------------------------------------------------------------------
# REMEMBER
# ----------------------------------------------------------------------


def test_remember_returns_non_empty_id(retriever: MemoryRetriever) -> None:
    doc_id = retriever.remember("hello", {})
    assert isinstance(doc_id, str)
    assert len(doc_id) == 32  # uuid4().hex
    assert retriever.count() == 1


def test_remember_then_search_finds_item(retriever: MemoryRetriever) -> None:
    doc_id = retriever.remember("l'utilisateur préfère le thé", {"k": "v"})
    hits = retriever.search("l'utilisateur préfère le thé", top_k=1)
    assert len(hits) == 1
    assert hits[0].id == doc_id
    assert hits[0].metadata["k"] == "v"


def test_remember_with_id_respects_id(retriever: MemoryRetriever) -> None:
    retriever.remember_with_id("fixed-id", "content", {"src": "import"})
    hits = retriever.search("content", top_k=1)
    assert hits[0].id == "fixed-id"


# ----------------------------------------------------------------------
# SEARCH
# ----------------------------------------------------------------------


def test_search_respects_top_k(retriever: MemoryRetriever) -> None:
    for i in range(5):
        retriever.remember(f"doc {i}", {"i": i})
    hits = retriever.search("doc 2", top_k=2)
    assert len(hits) == 2


def test_search_empty_corpus_returns_empty(retriever: MemoryRetriever) -> None:
    assert retriever.search("anything", top_k=3) == []


def test_search_raises_if_embedder_unavailable(
    fake_store: VectorStore,
) -> None:
    retriever = MemoryRetriever(
        embedder=FakeEmbedder(available=False),
        store=fake_store,
    )
    with pytest.raises(RuntimeError, match="SentenceEmbedder"):
        retriever.search("q", top_k=1)


def test_search_raises_if_store_unavailable(
    fake_embedder: FakeEmbedder,
) -> None:
    # VectorStore avec default factory + chromadb patché absent
    from unittest.mock import patch

    with patch(
        "forgecode.memory.vector_store.is_chromadb_installed",
        return_value=False,
    ):
        store = VectorStore(
            config=MemoryConfig(vector_store_path=Path("/tmp/fake-ko")),
        )
        retriever = MemoryRetriever(embedder=fake_embedder, store=store)
        with pytest.raises(RuntimeError, match="VectorStore"):
            retriever.search("q", top_k=1)


# ----------------------------------------------------------------------
# FORGET / CLEAR / COUNT
# ----------------------------------------------------------------------


def test_forget_removes_item(retriever: MemoryRetriever) -> None:
    doc_id = retriever.remember("to forget", {})
    retriever.forget(doc_id)
    assert retriever.count() == 0
    assert retriever.search("to forget", top_k=1) == []


def test_clear_empties(retriever: MemoryRetriever) -> None:
    retriever.remember("a", {})
    retriever.remember("b", {})
    retriever.clear()
    assert retriever.count() == 0


def test_count_consistent(retriever: MemoryRetriever) -> None:
    assert retriever.count() == 0
    retriever.remember("x", {})
    assert retriever.count() == 1
    retriever.remember("y", {})
    assert retriever.count() == 2
