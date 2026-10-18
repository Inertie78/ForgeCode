# benchmarks/context_ranking/metrics.py

"""Ranking evaluation metrics.

All metrics are computed on a single query result:

    - expected: the path that should be retrieved
    - ranked:   the ordered list of paths returned by the ranker

Metrics:
    - Hit@k:     1 if `expected` is in the top-k, else 0
    - ReciprocalRank: 1 / rank of `expected` (0 if absent)
    - nDCG@k:    Normalized Discounted Cumulative Gain at k
                 (binary relevance: 1 if expected, 0 otherwise)

The module also provides aggregation helpers to compute means
across a list of per-query results.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Sequence


# ---------------------------------------------------------------------------
# Per-query metrics
# ---------------------------------------------------------------------------


def hit_at_k(expected: str, ranked: Sequence[str], k: int) -> float:
    """Return 1.0 if `expected` is in the top-k of `ranked`, else 0.0."""
    if k <= 0:
        raise ValueError(f"k must be positive, got {k}")
    top_k = ranked[:k]
    return 1.0 if expected in top_k else 0.0


def reciprocal_rank(expected: str, ranked: Sequence[str]) -> float:
    """Return 1/rank of `expected` in `ranked`, or 0.0 if absent.

    Rank is 1-based (first result → 1.0, second → 0.5, ...).
    """
    for idx, path in enumerate(ranked, start=1):
        if path == expected:
            return 1.0 / idx
    return 0.0


def ndcg_at_k(expected: str, ranked: Sequence[str], k: int) -> float:
    """Return nDCG@k with binary relevance.

    DCG@k  = sum over i in [1..k] of rel_i / log2(i + 1)
    IDCG@k = 1 / log2(1 + 1) = 1.0   (only one relevant item)

    Because we have exactly one relevant item, nDCG@k reduces to
    DCG@k when `expected` is in the top-k, else 0.
    """
    if k <= 0:
        raise ValueError(f"k must be positive, got {k}")

    top_k = ranked[:k]
    if expected not in top_k:
        return 0.0

    rank = top_k.index(expected) + 1  # 1-based
    dcg = 1.0 / math.log2(rank + 1)
    idcg = 1.0 / math.log2(1 + 1)  # = 1.0
    return dcg / idcg


# ---------------------------------------------------------------------------
# Aggregated metrics
# ---------------------------------------------------------------------------


@dataclass(frozen=True, slots=True)
class Metrics:
    """Aggregated metrics across a list of queries."""

    hit_at_1: float
    hit_at_3: float
    hit_at_5: float
    mrr: float
    ndcg_at_10: float
    n_queries: int

    def as_dict(self) -> dict[str, float | int]:
        return {
            "hit@1": round(self.hit_at_1, 4),
            "hit@3": round(self.hit_at_3, 4),
            "hit@5": round(self.hit_at_5, 4),
            "mrr": round(self.mrr, 4),
            "ndcg@10": round(self.ndcg_at_10, 4),
            "n_queries": self.n_queries,
        }


def aggregate_metrics(
    per_query: Sequence[tuple[str, Sequence[str]]],
) -> Metrics:
    """Aggregate metrics over a sequence of (expected, ranked) pairs.

    Args:
        per_query: sequence of (expected_path, ranked_paths) tuples.

    Returns:
        A `Metrics` instance with mean values.
    """
    n = len(per_query)
    if n == 0:
        return Metrics(
            hit_at_1=0.0,
            hit_at_3=0.0,
            hit_at_5=0.0,
            mrr=0.0,
            ndcg_at_10=0.0,
            n_queries=0,
        )

    h1 = h3 = h5 = mrr = ndcg = 0.0
    for expected, ranked in per_query:
        h1 += hit_at_k(expected, ranked, 1)
        h3 += hit_at_k(expected, ranked, 3)
        h5 += hit_at_k(expected, ranked, 5)
        mrr += reciprocal_rank(expected, ranked)
        ndcg += ndcg_at_k(expected, ranked, 10)

    return Metrics(
        hit_at_1=h1 / n,
        hit_at_3=h3 / n,
        hit_at_5=h5 / n,
        mrr=mrr / n,
        ndcg_at_10=ndcg / n,
        n_queries=n,
    )


__all__ = [
    "hit_at_k",
    "reciprocal_rank",
    "ndcg_at_k",
    "Metrics",
    "aggregate_metrics",
]
