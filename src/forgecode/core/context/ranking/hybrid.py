# core/context/ranking/hybrid.py

"""Hybrid ranker — Reciprocal Rank Fusion (RRF) over multiple strategies.

RRF combines ranked lists from several strategies into one, using:

    score(doc) = Σ_r  weight_r · 1 / (k + rank_r(doc))

where `rank_r(doc)` is the position of `doc` in strategy `r`'s
result (1-based), and `k` is the RRF smoothing constant (60 by
convention, per Cormack et al., SIGIR 2009).

Key properties of RRF:
- Scale-invariant: only ranks matter, not raw scores.
- Commutative: the order of strategies does not affect the result.
- Robust: no normalization of scores needed across strategies.

Weights (from `HybridConfig.weights`) allow prioritizing some
strategies over others. Lexical gets a default weight of 0.5 to
mitigate its unconditional structural bonuses (see journal, Bloc 6,
"Note ouverte pour le chantier 6").

Design:
- Sub-rankers are instantiated at construction via a `ranker_factory`.
  Tests can inject a fake factory; production uses `build_ranker`.
- A strategy that raises during `rank()` propagates the error.
  No silent fallback (D-HYBRID-3).
"""

from __future__ import annotations

from collections import defaultdict
from typing import Callable

from forgecode.core.context.summarizer import ContextSummarizer
from forgecode.core.logger import LoggerManager

from .base import FileRanker, FileReader
from .config import HybridConfig

# ---------------------------------------------------------------------------
# Types
# ---------------------------------------------------------------------------

RankerFactory = Callable[[str], FileRanker]
"""Returns a ranker instance for a strategy name."""


# ---------------------------------------------------------------------------
# Ranker
# ---------------------------------------------------------------------------


class HybridRanker:
    """Ranker that fuses multiple strategies via weighted RRF.

    The ranker instantiates its sub-rankers at construction time
    (via `ranker_factory`). At `rank()` time, it queries each
    sub-ranker, then fuses the results.

    Files not returned by any sub-ranker are excluded entirely.
    Files returned by at least one sub-ranker receive a score
    composed of the sum of weighted reciprocal ranks.
    """

    def __init__(
        self,
        reader: FileReader,
        summarizer: ContextSummarizer | None = None,
        config: HybridConfig | None = None,
        ranker_factory: RankerFactory | None = None,
    ) -> None:
        """Initialize the hybrid ranker.

        Args:
            reader: Passed to sub-rankers that need it (bm25, sbert).
            summarizer: Passed to sub-rankers that need it (sbert).
            config: Hybrid configuration. If None, defaults are used.
            ranker_factory: Factory returning a FileRanker for a
                strategy name. If None, uses the default factory
                that calls `build_ranker` with the shared reader
                and summarizer. Tests should inject a fake.
        """
        self._config = config or HybridConfig()
        self._reader = reader
        self._summarizer = summarizer
        self._logger = LoggerManager.get_logger(__name__)

        if ranker_factory is None:
            raise ValueError(
                "HybridRanker requires a ranker_factory argument. "
                "In production, `build_ranker('hybrid', ...)` provides one."
            )
        self._rankers: list[tuple[str, FileRanker]] = [
            (name, ranker_factory(name)) for name in self._config.strategies
        ]

    @property
    def config(self) -> HybridConfig:
        return self._config

    def rank(
        self,
        files: list[str],
        root: str,
        query: str,
    ) -> list[tuple[str, float]]:
        """Rank files by fusing sub-ranker results via weighted RRF."""
        if not files or not query.strip():
            return []

        weighted_ranks = self._collect_ranks(files, root, query)
        if not weighted_ranks:
            return []

        total_weight = self._total_weight()
        if total_weight <= 0:
            self._logger.warning(
                "HybridRanker: total weight is zero, returning empty list"
            )
            return []

        scores = self._fuse(weighted_ranks, total_weight)

        ranked = sorted(
            scores.items(),
            key=lambda item: (-item[1], item[0]),
        )
        return ranked

    def _collect_ranks(
        self,
        files: list[str],
        root: str,
        query: str,
    ) -> dict[str, dict[str, int]]:
        """Query each sub-ranker and collect {strategy: {path: rank}}.

        Rank is 1-based (first result -> 1). Files absent from a
        strategy's result are simply not present in its inner dict.
        """
        result: dict[str, dict[str, int]] = {}
        for name, ranker in self._rankers:
            ranked = ranker.rank(files, root, query)
            result[name] = {
                path: rank + 1
                for rank, (path, _score) in enumerate(ranked)
            }
        return result

    def _total_weight(self) -> float:
        """Sum of weights for the strategies actually used."""
        return sum(
            self._config.weight_for(name)
            for name, _ in self._rankers
        )

    def _fuse(
        self,
        weighted_ranks: dict[str, dict[str, int]],
        total_weight: float,
    ) -> dict[str, float]:
        """Apply weighted RRF and return {path: score}."""
        scores: dict[str, float] = defaultdict(float)
        k = self._config.rrf_k

        for strategy, ranks in weighted_ranks.items():
            weight = self._config.weight_for(strategy) / total_weight
            for path, rank in ranks.items():
                scores[path] += weight / (k + rank)

        return dict(scores)
