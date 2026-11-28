# tests/memory/test_procedural.py

"""Tests unitaires pour ProceduralMemory.

Stratégie (D36) : on utilise un **faux client ChromaDB** injecté via
``VectorStore(client_factory=...)`` (D-VS-2 du bloc 7), plus un
**faux embedder** via ``SentenceEmbedder(model_factory=...)``
(D-EMB-2). Aucun mock de ChromaDB, aucun SBERT réel, aucun I/O
disque hors workspace temporaire.

Couvre D2 (collection dédiée), D3 (embedding objectif), D4 (échecs
mémorisés), D32 (fingerprint), D33 (plan_json compact), D41
(corruption skippée + comptée), D43 (fingerprint fourni par
l'appelant).
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import numpy as np
import pytest

from forgecode.core.embedding import SentenceEmbedder
from forgecode.memory.config import MemoryConfig
from forgecode.memory.plan_record import PlanRecord, now_utc_iso
from forgecode.memory.procedural import (
    ProceduralMemory,
    ProceduralMemoryError,
    compute_fingerprint,
)
from forgecode.memory.vector_store import VectorStore
from forgecode.core.planning.plan import Plan, PlanStep


# ----------------------------------------------------------------------
# FAKE CHROMA CLIENT (D36, D-VS-2)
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


# ----------------------------------------------------------------------
# FAKE EMBEDDER (D-EMB-2)
# ----------------------------------------------------------------------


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


def _make_plan() -> Plan:
    return Plan(
        objective="add a test for foo",
        steps=(
            PlanStep(id=1, description="write test", files=("tests/test_foo.py",)),
        ),
        is_complete=True,
    )


def _make_record(
    objective: str = "add a test for foo",
    outcome: str = "success",
    failure_reason: str = "",
    files_touched: tuple[str, ...] = ("tests/test_foo.py",),
) -> PlanRecord:
    return PlanRecord(
        objective=objective,
        plan=_make_plan(),
        files_touched=files_touched,
        outcome=outcome,  # type: ignore[arg-type]
        project_fingerprint="a1b2c3d4e5f60718",
        timestamp=now_utc_iso(),
        failure_reason=failure_reason,
    )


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


# ----------------------------------------------------------------------
# CONSTRUCTION
# ----------------------------------------------------------------------


def test_constructor_warns_on_wrong_collection(
    embedder: SentenceEmbedder, caplog
) -> None:
    store = VectorStore(
        config=MemoryConfig(vector_store_collection="facts"),
        client_factory=_fake_client_factory,
    )
    with caplog.at_level("WARNING"):
        ProceduralMemory(store=store, embedder=embedder)
    assert any("collection" in r.message for r in caplog.records)


# ----------------------------------------------------------------------
# REMEMBER / RECALL
# ----------------------------------------------------------------------


@pytest.mark.asyncio
async def test_remember_stores_record(memory: ProceduralMemory) -> None:
    record = _make_record()
    await memory.remember(record)
    assert await memory.count() == 1


@pytest.mark.asyncio
async def test_remember_is_idempotent(memory: ProceduralMemory) -> None:
    record = _make_record()
    await memory.remember(record)
    await memory.remember(record)
    assert await memory.count() == 1


@pytest.mark.asyncio
async def test_recall_returns_similar_plans(
    memory: ProceduralMemory,
) -> None:
    record = _make_record(objective="add a test for foo")
    await memory.remember(record)
    results = await memory.recall("add a unit test", k=1)
    assert len(results) == 1
    assert results[0].objective == "add a test for foo"


@pytest.mark.asyncio
async def test_recall_respects_top_k(memory: ProceduralMemory) -> None:
    for i in range(5):
        await memory.remember(
            _make_record(
                objective=f"objective {i}",
                files_touched=(f"file_{i}.py",),
            )
        )
    results = await memory.recall("objective", k=2)
    assert len(results) == 2


@pytest.mark.asyncio
async def test_recall_empty_store_returns_empty(
    memory: ProceduralMemory,
) -> None:
    assert await memory.recall("anything") == []


@pytest.mark.asyncio
async def test_recall_empty_objective_raises(
    memory: ProceduralMemory,
) -> None:
    with pytest.raises(ValueError, match="objective"):
        await memory.recall("")


@pytest.mark.asyncio
async def test_recall_invalid_k_raises(memory: ProceduralMemory) -> None:
    with pytest.raises(ValueError, match="k"):
        await memory.recall("x", k=0)


# ----------------------------------------------------------------------
# D4 — LES ÉCHECS SONT MÉMORISÉS
# ----------------------------------------------------------------------


@pytest.mark.asyncio
async def test_failures_are_remembered(memory: ProceduralMemory) -> None:
    record = _make_record(
        outcome="failure",
        failure_reason="tests failed: assert 1 == 2",
    )
    await memory.remember(record)
    results = await memory.recall("add a test for foo", k=1)
    assert len(results) == 1
    assert results[0].outcome == "failure"
    assert "assert 1 == 2" in results[0].failure_reason


# ----------------------------------------------------------------------
# FORGET
# ----------------------------------------------------------------------


@pytest.mark.asyncio
async def test_forget_removes_record(memory: ProceduralMemory) -> None:
    record = _make_record()
    await memory.remember(record)
    await memory.forget(record.record_id)
    assert await memory.count() == 0


@pytest.mark.asyncio
async def test_forget_unknown_is_noop(memory: ProceduralMemory) -> None:
    await memory.forget("deadbeefdeadbeef")  # ne lève pas


# ----------------------------------------------------------------------
# D41 — CORRUPTION SKIPPÉE + COMPTÉE
# ----------------------------------------------------------------------


@pytest.mark.asyncio
async def test_corrupted_record_is_skipped_and_counted(
    memory: ProceduralMemory, store: VectorStore, embedder: SentenceEmbedder
) -> None:
    # Injecte un record valide
    valid = _make_record(objective="valid objective")
    await memory.remember(valid)

    # Injecte un record corrompu directement dans le store
    bad_id = "corrupted000000"
    bad_metadata = {
        "record_id": bad_id,
        "objective": "corrupted",
        "outcome": "success",
        "project_fingerprint": "a1b2c3d4e5f60718",
        "timestamp": now_utc_iso(),
        "failure_reason": "",
        "files_touched_json": "[]",
        "plan_json": "{this is not valid json",
    }
    vec = embedder.embed(["corrupted"])[0]
    store.add(bad_id, vec, bad_metadata)

    results = await memory.recall("valid", k=10)
    # Le valide est retourné, le corrompu skippé
    assert len(results) == 1
    assert results[0].objective == "valid objective"

    stats = await memory.stats()
    assert stats["corrupted_seen"] == 1
    assert stats["total"] == 2


# ----------------------------------------------------------------------
# D32 — FINGERPRINT
# ----------------------------------------------------------------------


def test_compute_fingerprint_is_stable(tmp_path: Path) -> None:
    src = tmp_path / "src" / "forgecode"
    src.mkdir(parents=True)
    (src / "a.py").write_text("x = 1\n")
    (src / "b.py").write_text("y = 2\n")
    fp1 = compute_fingerprint(tmp_path)
    fp2 = compute_fingerprint(tmp_path)
    assert fp1 == fp2
    assert len(fp1) == 16


def test_compute_fingerprint_changes_on_content_change(
    tmp_path: Path,
) -> None:
    src = tmp_path / "src" / "forgecode"
    src.mkdir(parents=True)
    f = src / "a.py"
    f.write_text("x = 1\n")
    fp1 = compute_fingerprint(tmp_path)
    # Contenu de même taille mais différent (le mtime_ns change)
    f.write_text("y = 2\n")
    fp2 = compute_fingerprint(tmp_path)
    assert fp1 != fp2


def test_compute_fingerprint_missing_src_raises(
    tmp_path: Path,
) -> None:
    with pytest.raises(ProceduralMemoryError, match="not a directory"):
        compute_fingerprint(tmp_path)


def test_compute_fingerprint_empty_src_raises(tmp_path: Path) -> None:
    src = tmp_path / "src" / "forgecode"
    src.mkdir(parents=True)
    with pytest.raises(ProceduralMemoryError, match="no \\*\\.py"):
        compute_fingerprint(tmp_path)


# ----------------------------------------------------------------------
# D33 — plan_json compact et borné (L14)
# ----------------------------------------------------------------------


@pytest.mark.asyncio
async def test_plan_json_size_bounded(memory: ProceduralMemory) -> None:
    """Un plan max (10 étapes) tient sous _MAX_PLAN_JSON_BYTES."""
    steps = tuple(
        PlanStep(
            id=i,
            description=f"step {i} " + "x" * 100,
            files=(f"src/module_{i}.py",),
            symbols=(f"func_{i}",),
            success_criteria="test passes",
        )
        for i in range(1, 11)
    )
    plan = Plan(
        objective="big plan",
        steps=steps,
        is_complete=True,
        rationale="max size test",
    )
    record = PlanRecord(
        objective="big plan",
        plan=plan,
        files_touched=tuple(f"f{i}.py" for i in range(20)),
        outcome="success",
        project_fingerprint="a1b2c3d4e5f60718",
        timestamp=now_utc_iso(),
    )
    # Ne lève pas : la taille est sous la limite
    await memory.remember(record)
    # Round-trip via l'API publique (pas d'accès privé, pas de SLF001)
    fetched = await memory.get(record.record_id)
    assert fetched is not None
    assert fetched.objective == "big plan"
