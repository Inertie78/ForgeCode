# core/context/ranking/base.py

"""FileRanker Protocol — the common contract for all rankers.

A ranker takes a list of candidate file paths, a workspace root, and
a user query, and returns the paths that are relevant to the query,
sorted by descending score. Files with a non-positive score are
excluded from the result.

Contract (all implementations MUST honor it):

- Input:  files: list[str]   — relative paths (may be empty)
          root:  str         — workspace root, used for path-based signals
          query: str         — free-form user query (may be empty)

- Output: list[tuple[str, float]]
          - Sorted by score DESCENDING.
          - Ties broken by path ASCENDING (deterministic).
          - Every score is strictly > 0.
          - Empty list if no file scores > 0.

- Determinism: given the same inputs, `rank()` must return the
  same output. Callers rely on this for reproducible context builds.
"""

from __future__ import annotations

from typing import Protocol, runtime_checkable


@runtime_checkable
class FileRanker(Protocol):
    """Protocol implemented by every ranking strategy.

    This is a structural type: any class exposing a compatible
    `rank` method satisfies it, with no inheritance required. The
    `runtime_checkable` decorator enables `isinstance(x, FileRanker)`
    checks, at the cost of only checking method names (not signatures).

    Implementations should be stateless or treat their state as
    read-only after construction, so they can be shared across
    threads without external synchronization.
    """

    def rank(
        self,
        files: list[str],
        root: str,
        query: str,
    ) -> list[tuple[str, float]]:
        """Rank `files` against `query`, returning scored results.

        See module docstring for the full contract.
        """
        ...  # pragma: no cover — Protocol method

@runtime_checkable
class FileReader(Protocol):
    """Protocol for reading file contents.

    Implementations return the full text content of a path, or an
    empty string if the file is missing or unreadable. Errors must
    never propagate: an unreadable file is treated as empty, and
    the ranker simply skips it.

    `ContextFileReader` (in `context.file_reader`) satisfies this
    Protocol structurally; no adapter is needed.
    """

    def read(self, path: str) -> str:
        """Return the full text content of `path`, or "" on failure."""
        ...  # pragma: no cover — Protocol method
