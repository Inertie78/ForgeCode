# core/context/ranking/__init__.py

"""File ranking strategies for the context engine.

Public API:
- FileRanker: Protocol implemented by every ranker
- FileReader: Protocol for reading file contents (used by content-based rankers)
- LexicalRanker: lexical scorer (wraps FileScorer)
- BM25Ranker: Okapi BM25 (from scratch, no external dependency)
- build_ranker: factory keyed by strategy name

Future strategies (chantiers 5-6): sbert, hybrid.
"""

from .base import FileRanker, FileReader
from .bm25 import BM25Ranker
from .factory import build_ranker
from .lexical import LexicalRanker

__all__ = [
    "FileRanker",
    "FileReader",
    "LexicalRanker",
    "BM25Ranker",
    "build_ranker",
]
