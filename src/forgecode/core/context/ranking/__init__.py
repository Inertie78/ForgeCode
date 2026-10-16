# core/context/ranking/__init__.py

"""File ranking strategies for the context engine.

Public API:
- FileRanker: Protocol implemented by every ranker
- FileReader: Protocol for reading file contents
- LexicalRanker: lexical scorer (wraps FileScorer)
- BM25Ranker: Okapi BM25 (from scratch, no external dependency)
- SBERTRanker: semantic ranker via sentence-transformers
- HybridRanker: RRF fusion of multiple strategies
- RankingConfig + sub-configs: configuration model
- load_ranking_config: cached loader for config/ranking.json
- build_ranker: factory keyed by strategy name
"""

from .base import FileRanker, FileReader
from .bm25 import BM25Ranker
from .config import (
    BM25Config,
    HybridConfig,
    RankingConfig,
    RankingStrategy,
    SBERTConfig,
    load_ranking_config,
)
from .factory import build_ranker
from .hybrid import HybridRanker
from .lexical import LexicalRanker
from .sbert import SBERTRanker

__all__ = [
    # Protocols
    "FileRanker",
    "FileReader",
    # Rankers
    "LexicalRanker",
    "BM25Ranker",
    "SBERTRanker",
    "HybridRanker",
    # Config
    "RankingConfig",
    "BM25Config",
    "SBERTConfig",
    "HybridConfig",
    "RankingStrategy",
    "load_ranking_config",
    # Factory
    "build_ranker",
]
