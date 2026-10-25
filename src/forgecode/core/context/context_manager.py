# core/context/context_manager.py

"""ContextManager — high-level context orchestrator.

Pipeline: scan → rank → read → build.

The manager picks a ranking strategy from `config/ranking.json`
(via `load_ranking_config`) and builds a `FileRanker` with a
graceful fallback chain: if the configured strategy fails to
instantiate (e.g. missing optional dependency like
sentence-transformers), it falls back to simpler strategies
down to `lexical`, logging a single WARNING at startup.

Session tracking (for UI observability):
    - `session_files`: list of files that have been loaded (deduplicated,
      in order of first appearance)
    - `session_tokens`: cumulative estimated token count across all
      build_context() calls in this session

See Bloc 6, decisions D-CTX-1 to D-CTX-10.
"""

from __future__ import annotations

import os
import re
from typing import Any

from forgecode.core.logger import LoggerManager
from forgecode.sandbox.manager import SandboxManager

from .context_builder import ContextBuilder
from .file_reader import ContextFileReader
from .file_scanner import FileScanner
from .ranking import (
    FileRanker,
    RankingConfig,
    build_ranker,
    load_ranking_config,
)
from .summarizer import ContextSummarizer

# ---------------------------------------------------------------------------
# Fallback chain
# ---------------------------------------------------------------------------

_FALLBACK_CHAINS: dict[str, tuple[str, ...]] = {
    "hybrid": ("hybrid", "bm25", "lexical"),
    "sbert": ("sbert", "bm25", "lexical"),
    "bm25": ("bm25", "lexical"),
    "lexical": ("lexical",),
}


def _fallback_chain(strategy: str) -> tuple[str, ...]:
    """Return the fallback chain for `strategy`.

    Unknown strategies fall back to lexical only. This is defensive:
    it should not happen because `RankingStrategy` is a closed
    Literal, but a typo in a hand-edited config would otherwise
    silently fall through here.
    """
    return _FALLBACK_CHAINS.get(strategy, ("lexical",))


# ---------------------------------------------------------------------------
# Manager
# ---------------------------------------------------------------------------


class ContextManager:
    """High-level context orchestrator: scan → rank → build.

    Returns a list of context dicts:
    {
        "path": str,
        "content": str,
        "score": float,
        "is_summarized": bool,
    }

    The `score` is the ranking score from the active strategy.
    `is_summarized` is True when `content` is a summary produced
    by the summarizer (the full file exceeded the budget).

    Session tracking attributes (read-only for UI):
        session_files  : list[str] — files loaded, deduplicated, in order
        session_tokens : int       — cumulative estimated tokens
    """

    _PYTHON_PATH_PATTERN = re.compile(r"[\w/.-]+\.py")

    def __init__(
        self,
        workspace_root: str,
        max_tokens: int = 4096,
        strategy: str | None = None,
        ranking_config: RankingConfig | None = None,
        summarizer: ContextSummarizer | None = None,
    ) -> None:
        """Initialize the context manager.

        Args:
            workspace_root: Root of the workspace to scan.
            max_tokens: Token budget for the final context.
            strategy: Explicit ranking strategy override. If None,
                uses `ranking_config.strategy` (or the default
                from `config/ranking.json`).
            ranking_config: Ranking configuration. If None,
                `load_ranking_config()` is called (cached).
            summarizer: Summarizer used for oversized files.
                If None, a default `ContextSummarizer()` is used.
        """
        self.workspace_root = workspace_root
        self.max_tokens = max_tokens
        self._logger = LoggerManager.get_logger(__name__)

        self.sandbox = SandboxManager(root_dir=workspace_root)
        self.scanner = FileScanner()
        self.reader = ContextFileReader(sandbox=self.sandbox)
        self.builder = ContextBuilder(max_tokens)

        self.ranking_config = ranking_config or load_ranking_config()
        self.strategy = strategy or self.ranking_config.strategy
        self.summarizer = summarizer or ContextSummarizer()

        self._ranker: FileRanker = self._build_ranker_with_fallback()

        # ------------------------------------------------------------------
        # SESSION TRACKING (for UI observability)
        # ------------------------------------------------------------------
        self.session_files: list[str] = []
        self.session_tokens: int = 0

    # ------------------------------------------------------------------
    # Ranker construction (D-CTX-9: graceful fallback)
    # ------------------------------------------------------------------

    def _build_ranker_with_fallback(self) -> FileRanker:
        """Build the ranker, falling back to simpler strategies.

        Fallback order: <configured> → bm25 → lexical (see
        `_FALLBACK_CHAINS`). A single WARNING is logged if any
        fallback is applied; the logger is otherwise silent.
        """
        chain = _fallback_chain(self.strategy)
        last_error: Exception | None = None

        for candidate in chain:
            try:
                ranker = build_ranker(
                    candidate,  # type: ignore[arg-type]
                    reader=self.reader,
                    summarizer=self.summarizer,
                    config=self.ranking_config,
                )
            except Exception as exc:  # noqa: BLE001 — see D-CTX-9
                last_error = exc
                continue

            if candidate != self.strategy:
                self._logger.warning(
                    "Ranking strategy %r unavailable, fell back to %r "
                    "(reason: %s)",
                    self.strategy,
                    candidate,
                    last_error,
                )
            return ranker

        # Should never happen: lexical has no external dependency.
        raise RuntimeError(
            f"No ranking strategy available among {chain}. "
            f"Last error: {last_error}"
        )

    # ------------------------------------------------------------------
    # Scanning helpers
    # ------------------------------------------------------------------

    def _scan_files(self) -> list[str]:
        """Scan the workspace."""
        return self.scanner.scan(self.workspace_root)

    @staticmethod
    def _extract_paths(query: str) -> list[str]:
        """Extract Python paths mentioned in the query."""
        return ContextManager._PYTHON_PATH_PATTERN.findall(query)

    @staticmethod
    def _find_explicit_matches(
        files: list[str],
        paths: list[str],
    ) -> list[str]:
        """Find files explicitly mentioned by path."""
        if not paths:
            return []
        return [
            path
            for path in files
            if any(requested in path for requested in paths)
        ]

    @staticmethod
    def _find_name_matches(
        files: list[str],
        query: str,
    ) -> list[str]:
        """Find files whose name matches the query."""
        normalized_query = query.lower()
        return [
            path
            for path in files
            if (
                normalized_query in path.lower()
                or os.path.basename(path).lower() in normalized_query
            )
        ]

    def _find_direct_matches(
        self,
        files: list[str],
        query: str,
    ) -> list[str]:
        """Apply direct-match strategies (explicit paths, filenames)."""
        paths = self._extract_paths(query)
        matches = self._find_explicit_matches(files, paths)
        if matches:
            return matches
        return self._find_name_matches(files, query)

    def _read_matches(self, paths: list[str]) -> list[dict[str, Any]]:
        """Read the directly matched files."""
        return [
            {
                "path": path,
                "content": self.reader.read(path),
                "score": 1.0,
                "is_summarized": False,
            }
            for path in paths
        ]

    # ------------------------------------------------------------------
    # Ranking + build
    # ------------------------------------------------------------------

    def _build_scored_context(
        self,
        files: list[str],
        query: str,
    ) -> list[dict[str, Any]]:
        """Execute rank → build_bundle pipeline."""
        ranked = self._ranker.rank(files, self.workspace_root, query)
        bundle = self.builder.build_bundle(ranked, self.reader, query=query)
        return [
            {
                "path": cf.path,
                "content": cf.content,
                "score": cf.score,
                "is_summarized": cf.is_summarized,
            }
            for cf in bundle.files
        ]

    # ------------------------------------------------------------------
    # Session tracking
    # ------------------------------------------------------------------

    def _record_session_load(
        self,
        context_files: list[dict[str, Any]],
    ) -> None:
        """Record loaded files + estimated tokens in session stats.

        - session_files: deduplicated, order of first appearance
        - session_tokens: cumulative (len(content) // 4, common heuristic)

        Never raises: tracking must not break build_context.
        """
        try:
            for cf in context_files:
                path = cf.get("path")
                if not path:
                    continue
                if path not in self.session_files:
                    self.session_files.append(path)

                content = cf.get("content", "") or ""
                self.session_tokens += max(1, len(content) // 4)
        except Exception:  # noqa: BLE001
            self._logger.debug(
                "ContextManager: session tracking failed (non-fatal)",
                exc_info=True,
            )

    def reset_session(self) -> None:
        """Reset session stats (files + tokens). Idempotent."""
        self.session_files = []
        self.session_tokens = 0

    def get_session_stats(self) -> dict[str, Any]:
        """Return session stats (files + tokens) for UI consumers."""
        return {
            "files": list(self.session_files),
            "tokens": self.session_tokens,
        }

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    async def build_context(self, query: str) -> list[dict[str, Any]]:
        """Build the relevant context for a query.

        Side effect: records loaded files and estimated tokens in
        `session_files` / `session_tokens` for UI observability.
        """
        files = self._scan_files()

        direct_matches = self._find_direct_matches(files, query)
        if direct_matches:
            result = self._read_matches(direct_matches)
        else:
            result = self._build_scored_context(files, query)

        # Record for UI (best-effort, never raises)
        self._record_session_load(result)

        return result
