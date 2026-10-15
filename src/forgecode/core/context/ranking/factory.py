"""Factory for ranking strategies.

`build_ranker(strategy)` returns a fresh ranker instance for the
requested strategy. Unknown or unimplemented strategies raise
NotImplementedError with a clear message.

At the moment, only "lexical" is implemented. The remaining
strategies from the Bloc 6 roadmap (bm25, sbert, hybrid) will be
wired in as their respective chantiers land.
"""

from __future__ import annotations

from typing import Literal

from .base import FileRanker
from .lexical import LexicalRanker

RankingStrategy = Literal["lexical", "bm25", "sbert", "hybrid"]
"""Supported ranking strategy identifiers."""


def build_ranker(strategy: RankingStrategy) -> FileRanker:
    """Return a ranker for the given strategy.

    Args:
        strategy: One of the values in `RankingStrategy`.

    Returns:
        A fresh ranker instance (not shared, not cached).

    Raises:
        NotImplementedError: strategy is recognized but not yet
            implemented (bm25, sbert, hybrid).
        ValueError: strategy is not recognized.
    """
    if strategy == "lexical":
        return LexicalRanker()

    if strategy in ("bm25", "sbert", "hybrid"):
        raise NotImplementedError(
            f"Ranking strategy '{strategy}' is not implemented yet. "
            f"Landing in a future chantier of Bloc 6."
        )

    raise ValueError(f"Unknown ranking strategy: {strategy!r}")
