# tests/memory/test_recall_outcome_filter.py

"""Tests D34.2-02 : filtre ``outcome`` dans ``ProceduralMemory.recall``."""

from __future__ import annotations

import pytest

from forgecode.memory.procedural import ProceduralMemory


@pytest.fixture
async def memory_with_mixed_records(
    memory: ProceduralMemory,
    make_record,
) -> ProceduralMemory:
    """Peuple la mémoire avec 3 success + 2 failure."""
    for i, outcome in enumerate(
        ["success", "success", "success", "failure", "failure"]
    ):
        await memory.remember(
            make_record(
                objective=f"obj {i}",
                outcome=outcome,
                failure_reason="" if outcome == "success" else "test failure",
            )
        )
    return memory


# ----------------------------------------------------------------------
# Tests
# ----------------------------------------------------------------------


@pytest.mark.asyncio
async def test_recall_outcome_none_returns_all(
    memory_with_mixed_records: ProceduralMemory,
) -> None:
    """D34.2-02 : ``outcome=None`` → comportement 34.1 inchangé."""
    results = await memory_with_mixed_records.recall("obj", k=10, outcome=None)
    assert len(results) == 5


@pytest.mark.asyncio
async def test_recall_outcome_success_filters_out_failures(
    memory_with_mixed_records: ProceduralMemory,
) -> None:
    """D34.2-02 : ``outcome='success'`` ne retourne que les success."""
    results = await memory_with_mixed_records.recall("obj", k=10, outcome="success")
    assert len(results) == 3
    assert all(r.outcome == "success" for r in results)


@pytest.mark.asyncio
async def test_recall_outcome_failure_filters_out_successes(
    memory_with_mixed_records: ProceduralMemory,
) -> None:
    """D34.2-02 : ``outcome='failure'`` ne retourne que les failure."""
    results = await memory_with_mixed_records.recall("obj", k=10, outcome="failure")
    assert len(results) == 2
    assert all(r.outcome == "failure" for r in results)


@pytest.mark.asyncio
async def test_recall_outcome_filter_applied_before_truncation(
    memory_with_mixed_records: ProceduralMemory,
) -> None:
    """D34.2-02 : filtre **avant** troncature (sinon ``k`` imprévisible).

    Avec 5 records (3 success + 2 failure), ``k=2, outcome='success'``
    doit retourner 2 success — pas 0 (si on tronquait avant de filtrer
    et que les 2 premiers triés étaient des failure).
    """
    results = await memory_with_mixed_records.recall("obj", k=2, outcome="success")
    assert len(results) == 2
    assert all(r.outcome == "success" for r in results)


@pytest.mark.asyncio
async def test_recall_outcome_none_preserves_legacy_query_size(
    memory_with_mixed_records: ProceduralMemory,
    monkeypatch,
) -> None:
    """D34.2-02 : ``outcome=None`` → ``top_k=k`` exactement (rétrocompat 34.1)."""
    captured: dict[str, int] = {}
    original_search = memory_with_mixed_records._store.search

    def spy_search(vector, top_k):
        captured["top_k"] = top_k
        return original_search(vector, top_k=top_k)

    monkeypatch.setattr(
        memory_with_mixed_records._store, "search", spy_search
    )
    await memory_with_mixed_records.recall("obj", k=2, outcome=None)
    assert captured["top_k"] == 2
