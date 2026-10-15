# core/context/ranking/bm25.py

"""BM25 ranker — Okapi BM25 implemented from scratch.

No external dependency. The implementation follows the Robertson
& Spärck Jones IDF variant, which avoids negative IDF values when
a term appears in more than half the corpus (a common situation
on small codebases).

Formula (per query term q, per document D):

    IDF(q)     = ln(1 + (N - n(q) + 0.5) / (n(q) + 0.5))
    TF(q, D)   = (f(q,D) * (k1 + 1))
               / (f(q,D) + k1 * (1 - b + b * |D| / avgdl))
    score(D,Q) = Σ_{q ∈ Q} IDF(q) * TF(q, D)

where:
    N       = number of documents in the corpus
    n(q)    = number of documents containing q
    f(q,D)  = frequency of q in D
    |D|     = length of D in tokens
    avgdl   = average document length in tokens
    k1, b   = tunable parameters (defaults 1.5, 0.75)

Design:
- The BM25 index is built fresh on each `rank()` call. No caching
  yet: we don't know if caching pays off before measuring on real
  workspaces (see Bloc 6, D6-YAGNI).
- Files larger than `max_file_bytes` are skipped entirely: they
  don't enter the index and won't appear in the result.
- If the corpus exceeds `max_files`, the excess is dropped (by
  input order) and a warning is logged.
- Unreadable files are silently skipped (debug log).
"""

from __future__ import annotations

import math
from collections import Counter
from dataclasses import dataclass

from forgecode.core.logger import LoggerManager

from .base import FileReader
from .tokenizer import tokenize_code

# Defaults, exposed for tests and future configuration wiring.
DEFAULT_K1: float = 1.5
DEFAULT_B: float = 0.75
DEFAULT_MAX_FILE_BYTES: int = 500_000
DEFAULT_MAX_FILES: int = 10_000


@dataclass(frozen=True, slots=True)
class _Doc:
    """A tokenized document in the BM25 corpus."""

    path: str
    tokens: tuple[str, ...]
    length: int


class _BM25Index:
    """In-memory BM25 index, built once per rank() call.

    Kept private: the public surface is `BM25Ranker.rank()`.
    """

    def __init__(self, docs: list[_Doc]) -> None:
        self._docs = docs
        self._n = len(docs)
        if self._n == 0:
            self._avgdl = 0.0
            self._df: dict[str, int] = {}
        else:
            self._avgdl = sum(d.length for d in docs) / self._n
            # Document frequency: for each term, how many docs contain it.
            df: Counter[str] = Counter()
            for doc in docs:
                df.update(set(doc.tokens))
            self._df = dict(df)

    def score(self, query_tokens: list[str], k1: float, b: float) -> dict[str, float]:
        """Return {path: score} for every doc with a positive score."""
        if self._n == 0 or not query_tokens:
            return {}

        # Precompute IDF for each unique query term.
        idf: dict[str, float] = {}
        for term in set(query_tokens):
            n_q = self._df.get(term, 0)
            # Robertson & Spärck Jones variant: 1 + ... keeps IDF >= 0.
            idf[term] = math.log(1.0 + (self._n - n_q + 0.5) / (n_q + 0.5))

        scores: dict[str, float] = {}
        for doc in self._docs:
            tf_counter = Counter(doc.tokens)
            doc_len = doc.length
            # Denominator normalization factor for this document.
            denom_norm = k1 * (1.0 - b + b * doc_len / self._avgdl)
            total = 0.0
            for term in query_tokens:
                f = tf_counter.get(term, 0)
                if f == 0:
                    continue
                total += idf[term] * (f * (k1 + 1.0)) / (f + denom_norm)
            if total > 0.0:
                scores[doc.path] = total

        return scores


class BM25Ranker:
    """BM25 (Okapi) ranker with a pluggable file reader.

    The reader is injected so tests can supply an in-memory corpus
    without touching the filesystem. By default, callers are
    expected to pass a `ContextFileReader`-like object; if none is
    provided, `rank()` will read nothing (every file is treated as
    empty). This is deliberate: BM25Ranker does not instantiate a
    sandbox on its own.
    """

    def __init__(
        self,
        reader: FileReader,
        k1: float = DEFAULT_K1,
        b: float = DEFAULT_B,
        max_file_bytes: int = DEFAULT_MAX_FILE_BYTES,
        max_files: int = DEFAULT_MAX_FILES,
    ) -> None:
        if k1 <= 0:
            raise ValueError(f"k1 must be positive, got {k1}")
        if not 0.0 <= b <= 1.0:
            raise ValueError(f"b must be in [0, 1], got {b}")
        if max_file_bytes <= 0:
            raise ValueError(
                f"max_file_bytes must be positive, got {max_file_bytes}"
            )
        if max_files <= 0:
            raise ValueError(
                f"max_files must be positive, got {max_files}"
            )

        self._reader = reader
        self._k1 = k1
        self._b = b
        self._max_file_bytes = max_file_bytes
        self._max_files = max_files
        self._logger = LoggerManager.get_logger(__name__)

    @property
    def k1(self) -> float:
        return self._k1

    @property
    def b(self) -> float:
        return self._b

    def rank(
        self,
        files: list[str],
        root: str,
        query: str,
    ) -> list[tuple[str, float]]:
        """Rank `files` against `query` using BM25.

        Files whose content cannot be read, is empty after
        tokenization, or exceeds `max_file_bytes` are excluded from
        the corpus. If the corpus exceeds `max_files`, the input is
        truncated to the first `max_files` entries (a warning is
        logged).

        The `root` parameter is accepted for signature compatibility
        with FileRanker, but BM25 does not use it: the reader is
        expected to already be sandboxed to the appropriate root.
        """
        del root  # contract compatibility, unused

        query_tokens = tokenize_code(query)
        if not query_tokens:
            return []

        docs = self._build_corpus(files)
        if not docs:
            return []

        index = _BM25Index(docs)
        scores = index.score(query_tokens, self._k1, self._b)

        # Deterministic ordering: score desc, path asc on ties.
        ranked = sorted(scores.items(), key=lambda item: (-item[1], item[0]))
        return ranked

    def _build_corpus(self, files: list[str]) -> list[_Doc]:
        """Read and tokenize files, applying caps."""
        if len(files) > self._max_files:
            self._logger.warning(
                "BM25Ranker: %d files exceed max_files=%d, truncating",
                len(files),
                self._max_files,
            )
            files = files[: self._max_files]

        docs: list[_Doc] = []
        for path in files:
            try:
                content = self._reader.read(path)
            except Exception as exc:  # noqa: BLE001 — reader is external
                self._logger.debug(
                    "BM25Ranker: failed to read %s: %s", path, exc
                )
                continue

            if not content:
                continue

            # Cheap guard against pathological inputs, using UTF-8
            # byte length as a proxy for read cost.
            if len(content.encode("utf-8", errors="ignore")) > self._max_file_bytes:
                self._logger.debug(
                    "BM25Ranker: skipping oversized file %s", path
                )
                continue

            tokens = tokenize_code(content)
            if not tokens:
                continue

            docs.append(
                _Doc(path=path, tokens=tuple(tokens), length=len(tokens))
            )

        return docs
