# core/context/context_builder.py

"""Context builder — assembles the final LLM context.

The builder takes scored file paths, reads their content through a
reader (typically `ContextFileReader`), and packs as many as possible
within a token budget.
"""

from __future__ import annotations

from dataclasses import dataclass

from forgecode.core.logger import LoggerManager
from .summarizer import ContextSummarizer
from .tokenizer import (
    TokenBudget,
    TokenEstimator,
    get_default_estimator,
)


@dataclass
class ContextFile:
    """A single file included in the final context.

    Attributes:
        path: Source path.
        score: Ranking score (higher is more relevant).
        content: Either the raw file content, or a summary block when
            `is_summarized` is True.
        is_summarized: True if `content` is a rendered summary rather
            than the full source. Downstream consumers (LLM prompts)
            should treat this as a lossy representation.
    """

    path: str
    score: float
    content: str
    is_summarized: bool = False


@dataclass(frozen=True)
class ContextBundle:
    """Complete result of a context build, with a manifest.

    The manifest (`included`, `dropped`, `summarized`) provides full
    traceability: every candidate path ends up in exactly one of the
    three tuples, enabling debugging and replay.

    Invariants:
    - included, dropped, summarized are mutually disjoint
    - their union equals the set of non-empty candidate paths
    """

    files: list[ContextFile]
    tokens_used: int
    tokens_budget: int
    included: tuple[str, ...]
    dropped: tuple[str, ...]
    summarized: tuple[str, ...]
    query: str = ""

    def to_dict(self) -> dict:
        """Serialize to a JSON-compatible dict (for event_bus / logging)."""
        return {
            "query": self.query,
            "tokens_used": self.tokens_used,
            "tokens_budget": self.tokens_budget,
            "files_included": list(self.included),
            "files_dropped": list(self.dropped),
            "files_summarized": list(self.summarized),
            "num_files": len(self.files),
        }


class ContextBuilder:
    """Build the final context within a token budget.

    Pipeline:
    1. Sort scored files by descending score.
    2. For each file, read content via the reader.
    3. Skip empty files.
    4. Estimate token cost with the configured estimator.
    5. Include if it fits the budget; otherwise drop (tracked).
    6. Return the list of included files.

    Two entry points:
    - `build(scored, reader)` → list[ContextFile]  (legacy, stable)
    - `build_bundle(scored, reader, query="")` → ContextBundle
    """

    def __init__(
        self,
        max_tokens: int,
        context_ratio: float = 0.6,
        estimator: TokenEstimator | None = None,
        summarizer: ContextSummarizer | None = None,
    ) -> None:
        self.max_tokens = max_tokens
        self.context_ratio = context_ratio
        self.estimator = estimator or get_default_estimator()
        self.summarizer = summarizer
        self._logger = LoggerManager.get_logger(__name__)

    def build(self, scored_files, reader) -> list[ContextFile]:
        """Build the context and return the list of included files.

        Kept for backward compatibility with the previous API. New
        callers should prefer `build_bundle()` to obtain the manifest.
        """
        return self.build_bundle(scored_files, reader).files

    def build_bundle(
        self,
        scored_files,
        reader,
        query: str = "",
    ) -> ContextBundle:
        """Build the context and return a bundle with the full manifest.

        Oversized files are summarized when a `summarizer` is
        configured and the summary fits the remaining budget;
        otherwise they are dropped. In all cases, each non-empty
        candidate ends up in exactly one of `included`, `dropped`,
        or `summarized`.
        """

        budget = TokenBudget(
            max_tokens=self.max_tokens,
            context_ratio=self.context_ratio,
        )

        ranked = sorted(scored_files, key=lambda x: -x[1])

        files: list[ContextFile] = []
        included: list[str] = []
        dropped: list[str] = []
        summarized: list[str] = []
        used = 0

        for path, score in ranked:
            content = reader.read(path)

            if not content.strip():
                continue

            tokens = self.estimator.estimate(content)

            if budget.fits(tokens, used):
                files.append(ContextFile(path, score, content))
                included.append(path)
                used += tokens
                continue

            # Oversized: attempt summarization if configured.
            if self.summarizer is None:
                dropped.append(path)
                continue

            summary = self.summarizer.summarize(path, content)
            summary_text = summary.to_prompt()
            summary_tokens = self.estimator.estimate(summary_text)

            if not summary_text.strip() or not budget.fits(
                summary_tokens, used
            ):
                dropped.append(path)
                continue

            files.append(
                ContextFile(path, score, summary_text, is_summarized=True)
            )
            summarized.append(path)
            used += summary_tokens

        bundle = ContextBundle(
            files=files,
            tokens_used=used,
            tokens_budget=budget.effective,
            included=tuple(included),
            dropped=tuple(dropped),
            summarized=tuple(summarized),
            query=query,
        )

        self._log_build(bundle)
        return bundle

    def _log_build(self, bundle: ContextBundle) -> None:
        """Emit a structured debug line describing the build."""
        pct = 100 * bundle.tokens_used / max(1, bundle.tokens_budget)
        self._logger.debug(
            "Context built: %d files, %d/%d tokens (%.1f%%), %d dropped",
            len(bundle.files),
            bundle.tokens_used,
            bundle.tokens_budget,
            pct,
            len(bundle.dropped),
        )
