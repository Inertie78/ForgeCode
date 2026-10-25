# tests/cli/test_memory.py

"""Tests de ``forge memory`` via Typer CliRunner."""

from __future__ import annotations

from typing import Any

import pytest
from typer.testing import CliRunner

from forgecode.cli.app import app
from forgecode.memory.vector_store import SearchHit


runner = CliRunner()


# ----------------------------------------------------------------------
# FAKE RETRIEVER
# ----------------------------------------------------------------------


class FakeRetriever:
    """Retriever en mémoire pour les tests CLI."""

    def __init__(
        self,
        *,
        items: list[tuple[str, dict[str, Any]]] | None = None,
        hits: list[SearchHit] | None = None,
        available: bool = True,
    ) -> None:
        self._items = items or []
        self._hits = hits or []
        self._available = available
        self.cleared = False

    def is_available(self) -> bool:
        return self._available

    def count(self) -> int:
        return len(self._items)

    def list_ids(self):
        return list(self._items)

    def search(self, query: str, top_k: int = 5):
        return list(self._hits[:top_k])

    def forget(self, id: str) -> None:  # pylint: disable=redefined-builtin
        self._items = [(i, m) for i, m in self._items if i != id]

    def clear(self) -> None:
        self._items = []
        self.cleared = True


@pytest.fixture()
def fake_retriever_factory(monkeypatch: pytest.MonkeyPatch):
    """Patche ``_build_retriever_or_die`` pour retourner un fake."""

    holder: dict[str, FakeRetriever] = {}

    def install(fake: FakeRetriever) -> None:
        holder["retriever"] = fake
        monkeypatch.setattr(
            "forgecode.cli.commands.memory._build_retriever_or_die",
            lambda: fake,
        )

    return install


# ----------------------------------------------------------------------
# TESTS
# ----------------------------------------------------------------------


def test_stats_outputs_count(fake_retriever_factory) -> None:
    fake = FakeRetriever(items=[("a", {}), ("b", {})])
    fake_retriever_factory(fake)

    result = runner.invoke(app, ["memory", "stats"])

    assert result.exit_code == 0, result.stdout
    assert "2" in result.stdout


def test_search_returns_hits(fake_retriever_factory) -> None:
    fake = FakeRetriever(
        hits=[
            SearchHit(id="doc-a", distance=0.1, metadata={"k": "v"}),
            SearchHit(id="doc-b", distance=0.5, metadata={}),
        ],
    )
    fake_retriever_factory(fake)

    result = runner.invoke(app, ["memory", "search", "hello", "--top-k", "2"])

    assert result.exit_code == 0, result.stdout
    assert "doc-a" in result.stdout
    assert "doc-b" in result.stdout


def test_prune_requires_option(fake_retriever_factory) -> None:
    fake = FakeRetriever()
    fake_retriever_factory(fake)

    result = runner.invoke(app, ["memory", "prune"])

    assert result.exit_code == 2
    assert "exactly one" in result.stdout or "exactly one" in result.stderr


def test_clear_requires_yes(fake_retriever_factory) -> None:
    fake = FakeRetriever(items=[("a", {})])
    fake_retriever_factory(fake)

    result = runner.invoke(app, ["memory", "clear"])

    assert result.exit_code == 1
    assert not fake.cleared


def test_clear_with_yes_clears(fake_retriever_factory) -> None:
    fake = FakeRetriever(items=[("a", {}), ("b", {})])
    fake_retriever_factory(fake)

    result = runner.invoke(app, ["memory", "clear", "--yes"])

    assert result.exit_code == 0, result.stdout
    assert fake.cleared
