# tests/memory/conftest.py

"""Fixtures partagées pour les tests mémoire.

``FakeCollection``, ``FakeClient``, ``_fake_client_factory`` et
``_fake_model_factory`` sont **dupliqués** depuis
``tests/memory/test_procedural.py`` (TODO : factoriser dans un futur
refactor — hors scope D34.2 pour ne pas toucher aux 17 tests
existants du bloc 33).

``make_record`` / ``make_plan`` reproduisent les factories du bloc 33
(contrainte ``Plan.steps >= 1`` respectée).

D34.2-08 : ``_patch_sbert_available`` (autouse) fait croire à
``SentenceEmbedder.embed`` que ``sentence-transformers`` est installé.
La CI minimale n'installe pas ``[semantic]`` ; le ``model_factory``
injecté fournit l'implémentation réelle, mais le check de présence
est fait **avant** ``_ensure_model()`` dans ``embed()``. On
court-circuite donc ce check pour les tests mémoire (pas pour
``tests/core/test_embedding.py``, qui teste le vrai comportement).
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import numpy as np
import pytest

from forgecode.core.embedding import SentenceEmbedder
from forgecode.core.planning.plan import Plan, PlanStep
from forgecode.memory.config import MemoryConfig
from forgecode.memory.plan_record import PlanRecord, now_utc_iso
from forgecode.memory.procedural import ProceduralMemory
from forgecode.memory.vector_store import VectorStore


# ----------------------------------------------------------------------
# SBERT stub — D34.2-08
# ----------------------------------------------------------------------


@pytest.fixture(autouse=True)
def _patch_sbert_available(monkeypatch):
    """Fait croire à ``SentenceEmbedder`` que SBERT est installé.

    D34.2-08 : ``_fake_model_factory`` fournit un modèle factice
    déterministe, mais ``SentenceEmbedder.embed()`` vérifie
    ``is_sentence_transformers_installed()`` **avant** d'utiliser
    ``model_factory``. En CI minimale (sans ``[semantic]``), ce
    check lève ``RuntimeError``.

    On court-circuite donc ce check. Les tests de
    ``tests/core/test_embedding.py`` (qui testent le vrai
    comportement) ne sont **pas** affectés : le patch est scopé à
    ``tests/memory/``.
    """
    from forgecode.core import embedding as embedding_mod

    monkeypatch.setattr(
        embedding_mod,
        "is_sentence_transformers_installed",
        lambda: True,
    )


# ----------------------------------------------------------------------
# FAKES — dupliqués depuis test_procedural.py lignes 42-152
# TODO(refactor): factoriser avec test_procedural.py
# ----------------------------------------------------------------------


class FakeCollection:
    """Collection en mémoire avec vraie distance cosinus."""

    def __init__(self) -> None:
        self._store: dict[str, tuple[np.ndarray, dict]] = {}

    def upsert(
        self,
        ids: list[str],
        embeddings: list[list[float]],
        metadatas: list[dict],
        documents: list[str] | None = None,
    ) -> None:
        for i, item_id in enumerate(ids):
            vec = np.asarray(embeddings[i], dtype=np.float32)
            self._store[item_id] = (vec, metadatas[i])

    def query(
        self,
        query_embeddings: list[list[float]],
        n_results: int,
    ) -> dict[str, list[list[Any]]]:
        query = np.asarray(query_embeddings[0], dtype=np.float32)
        q_norm = np.linalg.norm(query) or 1.0
        scored: list[tuple[str, float, dict]] = []
        for item_id, (vec, meta) in self._store.items():
            v_norm = np.linalg.norm(vec) or 1.0
            cos = float(np.dot(query, vec) / (q_norm * v_norm))
            distance = 1.0 - cos  # cosine distance
            scored.append((item_id, distance, meta))
        scored.sort(key=lambda t: t[1])
        scored = scored[:n_results]
        return {
            "ids": [[s[0] for s in scored]],
            "distances": [[s[1] for s in scored]],
            "metadatas": [[s[2] for s in scored]],
        }

    def get(self, ids: list[str], include: list[str]) -> dict:
        metadatas = []
        out_ids = []
        for item_id in ids:
            if item_id in self._store:
                out_ids.append(item_id)
                metadatas.append(self._store[item_id][1])
        return {"ids": out_ids, "metadatas": metadatas}

    def delete(self, ids: list[str]) -> None:
        for item_id in ids:
            self._store.pop(item_id, None)

    def count(self) -> int:
        return len(self._store)


class FakeClient:
    def __init__(self) -> None:
        self._collections: dict[str, FakeCollection] = {}

    def get_or_create_collection(
        self, name: str, metadata: dict | None = None
    ) -> FakeCollection:
        if name not in self._collections:
            self._collections[name] = FakeCollection()
        return self._collections[name]

    def delete_collection(self, name: str) -> None:
        self._collections.pop(name, None)


def _fake_client_factory(_path: Path) -> FakeClient:
    return FakeClient()


def _fake_model_factory(_name: str) -> Any:
    """Modèle factice déterministe : hash du texte → vecteur 384D."""

    class _FakeModel:
        def encode(
            self,
            texts: list[str],
            convert_to_numpy: bool = True,
            normalize_embeddings: bool = True,
        ) -> np.ndarray:
            dim = 384
            out = np.zeros((len(texts), dim), dtype=np.float32)
            for i, text in enumerate(texts):
                seed = int.from_bytes(
                    text.encode("utf-8")[:8].ljust(8, b"\0"), "big"
                )
                rng = np.random.default_rng(seed)
                vec = rng.standard_normal(dim).astype(np.float32)
                if normalize_embeddings:
                    n = np.linalg.norm(vec)
                    if n > 0:
                        vec /= n
                out[i] = vec
            return out

    return _FakeModel()


# ----------------------------------------------------------------------
# FIXTURES
# ----------------------------------------------------------------------


@pytest.fixture
def store() -> VectorStore:
    return VectorStore(
        config=MemoryConfig(vector_store_collection="procedural_plans"),
        client_factory=_fake_client_factory,
    )


@pytest.fixture
def embedder() -> SentenceEmbedder:
    return SentenceEmbedder(model_factory=_fake_model_factory)


@pytest.fixture
def memory(store: VectorStore, embedder: SentenceEmbedder) -> ProceduralMemory:
    return ProceduralMemory(store=store, embedder=embedder)


@pytest.fixture
def make_record():
    """Factory fixture pour ``PlanRecord`` (D34.2-05).

    Reproduit ``_make_record`` du bloc 33 avec un ``Plan`` valide
    (au moins une ``PlanStep``, contrainte ``Plan.__post_init__``).
    """

    def _make(
        *,
        objective: str = "add a test for foo",
        outcome: str = "success",
        failure_reason: str = "",
        files_touched: tuple[str, ...] = ("tests/test_foo.py",),
        project_fingerprint: str = "a1b2c3d4e5f60718",
    ) -> PlanRecord:
        plan = Plan(
            objective=objective,
            steps=(
                PlanStep(
                    id=1,
                    description="write test",
                    files=files_touched,
                ),
            ),
            is_complete=True,
        )
        return PlanRecord(
            objective=objective,
            plan=plan,
            files_touched=files_touched,
            outcome=outcome,  # type: ignore[arg-type]
            project_fingerprint=project_fingerprint,
            timestamp=now_utc_iso(),
            failure_reason=failure_reason,
        )

    return _make
