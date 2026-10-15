# core/context/ranking/lexical.py

"""Lexical ranker — wraps the legacy FileScorer.

This ranker is a thin adapter: it delegates scoring to FileScorer
(kept for backward compatibility) and enforces the FileRanker
contract on the output (descending score, ascending path on ties,
positive scores only).

Migration note: FileScorer is scheduled for deprecation at the end
of Bloc 6. LexicalRanker will remain the "lexical" strategy in the
factory, but its internals may switch to a native implementation
once the other rankers (bm25, sbert, hybrid) are in place.
"""

from __future__ import annotations

from ..file_scorer import FileScorer


class LexicalRanker:
    """Lexical ranking strategy, backed by FileScorer.

    Scoring is delegated to `FileScorer.score()`, which combines
    filename, path, keyword, extension, and depth signals. This
    class adds nothing to the scoring itself: it only normalizes
    the output to match the FileRanker contract.

    Stateless after construction: safe to share across threads.
    """

    def __init__(self, scorer: FileScorer | None = None) -> None:
        """Initialize with an optional pre-built FileScorer.

        Args:
            scorer: If provided, used as-is. If None, a default
                FileScorer is instantiated. Injecting a scorer is
                mostly useful for tests.
        """
        self._scorer = scorer or FileScorer()

    def rank(
        self,
        files: list[str],
        root: str,
        query: str,
    ) -> list[tuple[str, float]]:
        """Rank `files` against `query` (see FileRanker contract)."""
        scored = self._scorer.score(files, root, query)

        # FileScorer already filters `score > 0`. We re-check defensively
        # so the contract holds even if the scorer's behavior changes.
        positive = [(path, score) for path, score in scored if score > 0.0]

        # Deterministic order: score desc, then path asc on ties.
        positive.sort(key=lambda item: (-item[1], item[0]))

        return positive
