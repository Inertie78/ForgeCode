# tests/memory/test_vector_store.py

"""Tests de VectorStore (chantier 2 du bloc 7).

10 tests unitaires avec un fake client en mémoire (L1 : pas de
ChromaDB, pas de disque). 1 test d'intégration marqué
``@pytest.mark.integration`` pour valider le vrai Chroma.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any
from unittest.mock import patch

import numpy as np
import pytest

from forgecode.memory.config import MemoryConfig
from forgecode.memory.vector_store import (
    SearchHit,
    VectorStore,
    is_chromadb_installed,
)


# ----------------------------------------------------------------------
# FAKE CLIENT
# ----------------------------------------------------------------------


class FakeCollection:
    """Collection Chroma-like en mémoire, sans I/O.

    Implémente le sous-ensemble de l'API utilisé par ``VectorStore``.
    """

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
            return {
                "ids": [[]],
                "distances": [[]],
                "metadatas": [[]],
            }

        query = np.asarray(query_embeddings[0], dtype=np.float32)
        qnorm = np.linalg.norm(query) or 1.0
        query_normalized = query / qnorm

        scored: list[tuple[str, float, dict[str, Any]]] = []
        for item_id, (emb, meta) in self._items.items():
            v = np.asarray(emb, dtype=np.float32)
            vnorm = np.linalg.norm(v) or 1.0
            cosine_sim = float(np.dot(query_normalized, v / vnorm))
            distance = 1.0 - cosine_sim
            scored.append((item_id, distance, meta))

        scored.sort(key=lambda x: x[1])
        top = scored[:n_results]

        return {
            "ids": [[item_id for item_id, _, _ in top]],
            "distances": [[distance for _, distance, _ in top]],
            "metadatas": [[meta for _, _, meta in top]],
        }

    def get(
        self,
        *,
        ids: list[str] | None = None,
        include: list[str] | None = None,
    ) -> dict[str, Any]:
        target_ids = list(self._items.keys()) if ids is None else [
            i for i in ids if i in self._items
        ]
        return {
            "ids": target_ids,
            "metadatas": [self._items[i][1] for i in target_ids],
        }

    def count(self) -> int:
        return len(self._items)


class FakeClient:
    """Client Chroma-like en mémoire."""

    def __init__(self) -> None:
        self._collections: dict[str, FakeCollection] = {}
        self.deleted_collections: list[str] = []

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
            self.deleted_collections.append(name)
        else:
            raise ValueError(f"Collection {name!r} does not exist.")


@pytest.fixture()
def fake_client() -> FakeClient:
    """Fake client in-memory, partagé entre les instances de test."""
    return FakeClient()


@pytest.fixture()
def store(fake_client: FakeClient) -> VectorStore:
    """VectorStore avec fake client injecté."""
    return VectorStore(
        config=MemoryConfig(vector_store_path=Path("/tmp/fake-store")),
        client_factory=lambda _path: fake_client,
    )


def _rand_vector(dim: int = 8, seed: int = 0) -> np.ndarray:
    rng = np.random.default_rng(seed)
    v = rng.normal(size=dim).astype(np.float32)
    return v / np.linalg.norm(v)


# ----------------------------------------------------------------------
# CONSTRUCTION / DISPONIBILITÉ
# ----------------------------------------------------------------------


def test_default_config_when_none() -> None:
    store = VectorStore(client_factory=lambda _p: FakeClient())
    assert store.config.vector_store_collection == "default"
    assert store.config.vector_store_path.is_absolute()


def test_is_available_true_with_injected_factory() -> None:
    """Factory injectée → toujours disponible (D-VS-2)."""
    store = VectorStore(client_factory=lambda _p: FakeClient())
    assert store.is_available() is True


def test_is_available_matches_find_spec_with_default_factory() -> None:
    """Factory par défaut → dépend de find_spec."""
    store = VectorStore()
    assert store.is_available() is is_chromadb_installed()


def test_client_not_instantiated_at_init(fake_client: FakeClient) -> None:
    """Le client n'est PAS créé à l'init (lazy)."""
    called: list[Path] = []

    def spy_factory(path: Path) -> FakeClient:
        called.append(path)
        return fake_client

    VectorStore(
        config=MemoryConfig(vector_store_path=Path("/tmp/fake-lazy")),
        client_factory=spy_factory,
    )
    assert called == []


# ----------------------------------------------------------------------
# ADD / SEARCH
# ----------------------------------------------------------------------


def test_add_then_search_returns_item(store: VectorStore) -> None:
    vec = _rand_vector(seed=1)
    store.add("id1", vec, {"agent": "alice", "kind": "thought"})

    hits = store.search(vec, top_k=1)

    assert len(hits) == 1
    assert hits[0].id == "id1"
    assert hits[0].distance < 1e-5
    assert hits[0].metadata["agent"] == "alice"


def test_search_returns_top_k_sorted(store: VectorStore) -> None:
    base = _rand_vector(seed=10)
    close = base + 0.01 * _rand_vector(seed=11)
    close = close / np.linalg.norm(close)
    far = _rand_vector(seed=12)

    store.add("close", close, {})
    store.add("far", far, {})

    hits = store.search(base, top_k=2)

    assert [h.id for h in hits] == ["close", "far"]
    assert hits[0].distance < hits[1].distance


def test_search_on_empty_store_returns_empty(store: VectorStore) -> None:
    hits = store.search(_rand_vector(), top_k=5)
    assert hits == []


def test_search_respects_top_k(store: VectorStore) -> None:
    for i in range(5):
        store.add(f"id{i}", _rand_vector(seed=i), {})

    hits = store.search(_rand_vector(seed=99), top_k=2)
    assert len(hits) == 2


def test_search_invalid_top_k_raises(store: VectorStore) -> None:
    with pytest.raises(ValueError, match="top_k"):
        store.search(_rand_vector(), top_k=0)


def test_add_batch_many(store: VectorStore) -> None:
    items = [
        (f"id{i}", _rand_vector(seed=i), {"i": i})
        for i in range(3)
    ]
    store.add_batch(items)
    assert store.count() == 3


# ----------------------------------------------------------------------
# GET / DELETE / COUNT / CLEAR
# ----------------------------------------------------------------------


def test_get_returns_hit(store: VectorStore) -> None:
    store.add("id1", _rand_vector(), {"agent": "bob"})
    hit = store.get("id1")
    assert hit is not None
    assert hit.id == "id1"
    assert hit.metadata["agent"] == "bob"
    assert hit.distance == 0.0


def test_get_missing_returns_none(store: VectorStore) -> None:
    assert store.get("absent") is None


def test_delete_removes_item(store: VectorStore) -> None:
    store.add("id1", _rand_vector(), {})
    store.delete("id1")
    assert store.get("id1") is None
    assert store.count() == 0


def test_clear_empties_store(store: VectorStore, fake_client: FakeClient) -> None:
    store.add("id1", _rand_vector(), {})
    store.add("id2", _rand_vector(seed=2), {})
    store.clear()

    assert store.count() == 0
    # D-VS-9 : drop + recreate
    assert "default" in fake_client.deleted_collections


def test_similarity_property() -> None:
    hit = SearchHit(id="x", distance=0.25, metadata={})
    assert hit.similarity == pytest.approx(0.75)

def test_list_ids_returns_sorted_pairs(store: VectorStore) -> None:
    store.add("b", _rand_vector(seed=1), {"k": "vb"})
    store.add("a", _rand_vector(seed=2), {"k": "va"})
    store.add("c", _rand_vector(seed=3), {"k": "vc"})

    pairs = store.list_ids()

    assert [p[0] for p in pairs] == ["a", "b", "c"]
    assert all(isinstance(p[1], dict) for p in pairs)
    assert pairs[0][1]["k"] == "va"


def test_list_ids_on_empty_store(store: VectorStore) -> None:
    assert store.list_ids() == []


# ----------------------------------------------------------------------
# ERREURS
# ----------------------------------------------------------------------

def test_add_raises_when_chromadb_missing_default_factory(
    tmp_path: Path,
) -> None:
    """Sans factory injectée : check Chroma, puis RuntimeError."""
    with patch(
        "forgecode.memory.vector_store.is_chromadb_installed",
        return_value=False,
    ):
        store = VectorStore(
            config=MemoryConfig(vector_store_path=tmp_path / "chroma"),
            # PAS de client_factory → défaut
        )
        with pytest.raises(RuntimeError, match="chromadb"):
            store.add("id", _rand_vector(), {})


def test_search_raises_when_chromadb_missing_default_factory(
    tmp_path: Path,
) -> None:
    """Sans factory injectée : check Chroma, puis RuntimeError."""
    with patch(
        "forgecode.memory.vector_store.is_chromadb_installed",
        return_value=False,
    ):
        store = VectorStore(
            config=MemoryConfig(vector_store_path=tmp_path / "chroma"),
        )
        with pytest.raises(RuntimeError, match="chromadb"):
            store.search(_rand_vector(), top_k=1)


def test_add_rejects_non_ndarray(store: VectorStore) -> None:
    with pytest.raises(ValueError, match="np.ndarray"):
        store.add("id", [0.1, 0.2, 0.3], {})  # type: ignore[arg-type]


def test_add_rejects_2d_vector(store: VectorStore) -> None:
    with pytest.raises(ValueError, match="1D"):
        store.add("id", np.zeros((2, 8), dtype=np.float32), {})


# ----------------------------------------------------------------------
# INTÉGRATION (nécessite chromadb installé)
# ----------------------------------------------------------------------


@pytest.mark.integration
def test_integration_persistence(tmp_path: Path) -> None:
    """Avec le vrai ChromaDB : persistance entre deux instances."""
    pytest.importorskip("chromadb")

    config = MemoryConfig(vector_store_path=tmp_path / "chroma")
    vec = _rand_vector(seed=42)

    # Instance 1 : ajoute
    store1 = VectorStore(config=config)
    store1.add("persist-id", vec, {"marker": "persist"})
    assert store1.count() == 1

    # Instance 2 : sur le même path, doit voir les données
    store2 = VectorStore(config=config)
    assert store2.count() == 1
    hit = store2.get("persist-id")
    assert hit is not None
    assert hit.metadata["marker"] == "persist"

    # Cleanup
    store2.clear()
