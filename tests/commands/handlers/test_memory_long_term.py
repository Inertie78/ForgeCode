# tests/commands/handlers/test_memory_long_term.py

"""Tests du handler memory.long-term (CLI only)."""

from __future__ import annotations

from types import SimpleNamespace
from unittest.mock import MagicMock, patch

from forgecode.commands.adapters import CliContext
from forgecode.commands.handlers.memory_long_term import memory_long_term_handler


def _ctx() -> tuple[CliContext, list[str]]:
    rendered: list[str] = []
    return CliContext(echo=rendered.append), rendered


def test_memory_usage() -> None:
    ctx, rendered = _ctx()
    memory_long_term_handler(ctx, "")
    assert "usage: memory long-term" in rendered[0]


def test_stats_unavailable() -> None:
    ctx, _rendered = _ctx()
    with patch(
        "forgecode.commands.handlers.memory_long_term._build_retriever_or_none",
        return_value=None,
    ):
        memory_long_term_handler(ctx, "stats")
    # Pas de crash (pas d'assertion spécifique)


def test_stats_ok() -> None:
    mock = MagicMock()
    mock.count.return_value = 42
    ctx, rendered = _ctx()
    with patch(
        "forgecode.commands.handlers.memory_long_term._build_retriever_or_none",
        return_value=mock,
    ):
        memory_long_term_handler(ctx, "stats")
    output = "\n".join(rendered)
    assert "available: yes" in output
    assert "42" in output


def test_search_no_query() -> None:
    ctx, rendered = _ctx()
    memory_long_term_handler(ctx, "search")
    assert "usage" in rendered[0].lower()


def test_search_ok() -> None:
    mock = MagicMock()
    mock.search.return_value = [
        SimpleNamespace(id="abc", similarity=0.95, metadata={"tag": "x"}),
    ]
    ctx, rendered = _ctx()
    with patch(
        "forgecode.commands.handlers.memory_long_term._build_retriever_or_none",
        return_value=mock,
    ):
        memory_long_term_handler(ctx, "search query here")
    output = "\n".join(rendered)
    assert "Top 1 result" in output
    assert "abc" in output


def test_clear_refused_without_yes() -> None:
    ctx, rendered = _ctx()
    memory_long_term_handler(ctx, "clear")
    assert "Refusing to clear" in rendered[0]


def test_prune_requires_option() -> None:
    ctx, rendered = _ctx()
    memory_long_term_handler(ctx, "prune")
    assert "exactly one" in rendered[0]


def test_download_model_routed() -> None:
    """Vérifie que ``download-model`` est routé (mock SentenceEmbedder)."""
    mock_embedder = MagicMock()
    mock_embedder.embed.return_value = [[0.0]]
    ctx, rendered = _ctx()
    with patch(
        "forgecode.core.embedding.SentenceEmbedder",
        return_value=mock_embedder,
    ):
        memory_long_term_handler(ctx, "download-model")
    assert any("downloaded" in line for line in rendered)
