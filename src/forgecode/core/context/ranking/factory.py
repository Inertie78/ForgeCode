# core/context/ranking/factory.py

"""Factory for ranking strategies.

`build_ranker(strategy)` returns a fresh ranker instance for the
requested strategy. Unknown or unimplemented strategies raise
NotImplementedError with a clear message.

Implemented: lexical, bm25.
Pending:     sbert, hybrid (chantiers 5-6 of Bloc 6).
"""

from __future__ import annotations

from typing import Literal

from .base import FileRanker, FileReader
from .bm25 import BM25Ranker
from .lexical import LexicalRanker

RankingStrategy = Literal["lexical", "bm25", "sbert", "hybrid"]
"""Supported ranking strategy identifiers."""


def build_ranker(
    strategy: RankingStrategy,
    reader: FileReader | None = None,
) -> FileRanker:
    """Return a ranker for the given strategy.

    Args:
        strategy: One of the values in `RankingStrategy`.
        reader: Required for strategies that read file contents
            (currently: bm25). Ignored by purely path-based rankers
            (lexical). If a required reader is missing, a ValueError
            is raised.

    Returns:
        A fresh ranker instance (not shared, not cached).

    Raises:
        NotImplementedError: strategy is recognized but not yet
            implemented (sbert, hybrid).
        ValueError: strategy is unknown, or a required argument is
            missing (e.g. reader for bm25).
    """
    if strategy == "lexical":
        return LexicalRanker()

    if strategy == "bm25":
        if reader is None:
            raise ValueError(
                "build_ranker('bm25') requires a reader argument "
                "(a FileReader-compatible object, typically "
                "ContextFileReader)."
            )
        return BM25Ranker(reader=reader)

    if strategy in ("sbert", "hybrid"):
        raise NotImplementedError(
            f"Ranking strategy '{strategy}' is not implemented yet. "
            f"Landing in a future chantier of Bloc 6."
        )

    raise ValueError(f"Unknown ranking strategy: {strategy!r}")
