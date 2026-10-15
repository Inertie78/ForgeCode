"""File ranking strategies for the context engine.

Public API:
- FileRanker: Protocol implemented by every ranker
- LexicalRanker: lexical scorer (wraps FileScorer)
- build_ranker: factory keyed by strategy name

Future strategies (chantiers 3-6): bm25, sbert, hybrid.
"""

from .base import FileRanker
from .factory import build_ranker
from .lexical import LexicalRanker

__all__ = [
    "FileRanker",
    "LexicalRanker",
    "build_ranker",
]
