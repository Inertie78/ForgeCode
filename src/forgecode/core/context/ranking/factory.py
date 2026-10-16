# core/context/ranking/factory.py

"""Factory for ranking strategies.

`build_ranker(strategy, ...)` returns a fresh ranker instance for
the requested strategy. Unknown or unimplemented strategies raise
NotImplementedError with a clear message.

Implemented: lexical, bm25, sbert.
Pending:     hybrid (chantier 6).
"""

from __future__ import annotations

from .base import FileRanker, FileReader
from .bm25 import BM25Ranker
from .config import RankingConfig, RankingStrategy
from .lexical import LexicalRanker
from .sbert import SBERTRanker
from forgecode.core.context.summarizer import ContextSummarizer


def build_ranker(
    strategy: RankingStrategy,
    reader: FileReader | None = None,
    summarizer: ContextSummarizer | None = None,
    config: RankingConfig | None = None,
) -> FileRanker:
    """Return a ranker for the given strategy.

    Args:
        strategy: One of the values in `RankingStrategy`.
        reader: Required for strategies that read file contents
            (bm25, sbert). Ignored by lexical.
        summarizer: Required for sbert (files are summarized before
            encoding). Ignored by lexical and bm25.
        config: Full ranking config. If None, defaults are used.
            The sub-config for the selected strategy is pulled from
            this object.

    Returns:
        A fresh ranker instance (not shared, not cached).

    Raises:
        NotImplementedError: strategy is recognized but not yet
            implemented (hybrid).
        ValueError: strategy is unknown, or a required argument is
            missing.
    """
    cfg = config or RankingConfig()

    if strategy == "lexical":
        return LexicalRanker()

    if strategy == "bm25":
        if reader is None:
            raise ValueError(
                "build_ranker('bm25') requires a reader argument."
            )
        return BM25Ranker(
            reader=reader,
            k1=cfg.bm25.k1,
            b=cfg.bm25.b,
        )

    if strategy == "sbert":
        if reader is None:
            raise ValueError(
                "build_ranker('sbert') requires a reader argument."
            )
        if summarizer is None:
            raise ValueError(
                "build_ranker('sbert') requires a summarizer argument."
            )
        return SBERTRanker(
            reader=reader,
            summarizer=summarizer,
            config=cfg.sbert,
        )

    if strategy == "hybrid":
        raise NotImplementedError(
            "Ranking strategy 'hybrid' is not implemented yet. "
            "Landing in chantier 6 of Bloc 6."
        )

    raise ValueError(f"Unknown ranking strategy: {strategy!r}")
