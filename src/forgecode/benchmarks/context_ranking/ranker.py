# benchmarks/context_ranking/ranker.py

"""Ranking benchmark runner.

For each strategy, this module:
1. Builds a ranker via `build_ranker(strategy, reader, summarizer)`.
2. Runs the ranker on every query of the dataset.
3. Computes aggregated metrics (Hit@k, MRR, nDCG).

The benchmark is deterministic: it does not touch the filesystem
beyond reading the dataset and the source files via the reader.

Usage::

    from forgecode.benchmarks.context_ranking.ranker import benchmark_ranking

    results = benchmark_ranking(dataset, strategies=["lexical", "bm25"])
    for strategy, metrics in results.items():
        print(strategy, metrics.as_dict())
"""

from __future__ import annotations

from pathlib import Path
from typing import Iterable

from forgecode.core.context.file_reader import ContextFileReader
from forgecode.core.context.file_scanner import FileScanner
from forgecode.core.context.ranking import build_ranker
from forgecode.core.context.ranking.config import (
    RankingConfig,
    RankingStrategy,
    load_ranking_config,
)
from forgecode.core.context.summarizer import ContextSummarizer
from forgecode.core.logger import LoggerManager
from forgecode.sandbox.manager import SandboxManager

from .loader import Dataset
from .metrics import Metrics, aggregate_metrics


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------


_DEFAULT_STRATEGIES: tuple[RankingStrategy, ...] = (
    "lexical",
    "bm25",
    "sbert",
    "hybrid",
)


def benchmark_ranking(
    dataset: Dataset,
    strategies: Iterable[str] | None = None,
    config: RankingConfig | None = None,
    top_k: int = 10,
) -> dict[str, Metrics]:
    """Run the ranking benchmark on `dataset`.

    Args:
        dataset: Loaded dataset (from `load_dataset`).
        strategies: List of strategy names to test. If None, uses
            ("lexical", "bm25", "sbert", "hybrid").
        config: Ranking config. If None, loaded from JSON (cached).
        top_k: Number of results to keep per query (for nDCG@k).
            Must be >= 10 to allow nDCG@10 computation.

    Returns:
        A dict {strategy_name: Metrics}.

    Raises:
        ValueError: if a strategy is unknown or top_k < 10.
    """
    if top_k < 10:
        raise ValueError(
            f"top_k must be >= 10 for nDCG@10 computation, got {top_k}"
        )

    logger = LoggerManager.get_logger(__name__)
    cfg = config or load_ranking_config()
    strategy_list = _resolve_strategies(strategies)

    # Scan the workspace once (used by all strategies).
    root = dataset.root
    files = FileScanner().scan(str(root))
    logger.info(
        "🧪 [RANK] %d files to rank, %d queries, %d strategies",
        len(files), dataset.size, len(strategy_list),
    )
    if not files:
        raise ValueError(
            f"No files found under {root}. "
            f"Check the dataset's 'root' path."
        )

    sandbox = SandboxManager(root_dir=str(root))
    reader = ContextFileReader(sandbox=sandbox)
    summarizer = ContextSummarizer()

    return {
        strategy: _run_single_strategy(
            strategy, dataset, files, root, reader, summarizer, cfg, top_k,
        )
        for strategy in strategy_list
    }


def build_full_report(
    dataset: Dataset,
    strategies: Iterable[str] | None = None,
    config: RankingConfig | None = None,
    top_k: int = 10,
) -> dict:
    """Run the benchmark and return a JSON-compatible dict.

    Convenience wrapper around `benchmark_ranking` for CLI usage.
    """
    results = benchmark_ranking(
        dataset, strategies=strategies, config=config, top_k=top_k,
    )
    return {
        "dataset": dataset.name,
        "root": str(dataset.root),
        "n_queries": dataset.size,
        "top_k": top_k,
        "strategies": {
            name: metrics.as_dict()
            for name, metrics in results.items()
        },
    }


# ---------------------------------------------------------------------------
# Internals
# ---------------------------------------------------------------------------


def _resolve_strategies(
    strategies: Iterable[str] | None,
) -> list[RankingStrategy]:
    """Normalize `strategies` to a list of valid strategy names.

    Rejects unknown names early (before scanning the workspace) so
    the caller gets a clear error rather than a cryptic `build_ranker`
    failure half-way through.

    Raises:
        ValueError: if any strategy is not in the supported set.
    """
    if strategies is None:
        return list(_DEFAULT_STRATEGIES)

    valid: set[str] = set(_DEFAULT_STRATEGIES)
    resolved: list[RankingStrategy] = []
    for raw in strategies:
        if raw not in valid:
            raise ValueError(
                f"Unknown strategy: {raw!r} "
                f"(expected one of {sorted(valid)})"
            )
        # We just checked `raw in valid`, so this cast is safe.
        resolved.append(raw)  # type: ignore[arg-type]

    if not resolved:
        raise ValueError("strategies must not be empty")
    return resolved


def _run_single_strategy(
    strategy: RankingStrategy,
    dataset: Dataset,
    files: list[str],
    root: Path,
    reader: ContextFileReader,
    summarizer: ContextSummarizer,
    cfg: RankingConfig,
    top_k: int,
) -> Metrics:
    """Run one strategy on `dataset` and return aggregated metrics.

    Extracted from `benchmark_ranking` to keep that function under
    the R0914 threshold (21 locals → 8).

    `strategy` is typed `RankingStrategy` so that `build_ranker`
    (which expects a `Literal[...]`) accepts it without a cast.
    """
    logger = LoggerManager.get_logger(__name__)
    logger.info("🧪 [RANK] Running strategy %r", strategy)

    ranker = build_ranker(
        strategy, reader=reader, summarizer=summarizer, config=cfg,
    )
    per_query: list[tuple[str, list[str]]] = []
    for q in dataset.queries:
        ranked = ranker.rank(files, str(root), q.query)
        paths = [path for path, _score in ranked[:top_k]]
        per_query.append((q.expected, paths))

    metrics = aggregate_metrics(per_query)
    logger.info(
        "🧪 [RANK] %r: hit@1=%.3f, mrr=%.3f, n_queries=%d",
        strategy, metrics.hit_at_1, metrics.mrr, metrics.n_queries,
    )
    return metrics


__all__ = [
    "benchmark_ranking",
    "build_full_report",
]
