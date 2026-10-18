# core/context/summarizer/core.py

"""Hybrid AST + optional-LLM summarizer (orchestration).

This module owns the decision logic: when to call the LLM, when to
fall back to AST, when to fall back to regex, and how to enforce
the timeout. Extraction itself lives in `ast_extractor` and
`regex_extractor`; data model lives in `models`.

Thread safety: instances are stateless (config + hook are read-only)
and safe to share across threads. The LLM hook itself must be
thread-safe if concurrent summarization is desired.
"""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor, TimeoutError as FuturesTimeout

from forgecode.core.logger import LoggerManager

from .ast_extractor import extract_ast
from .models import ContextSummary, SummarizerConfig, SummarizerFn
from .regex_extractor import extract_regex

# ---------------------------------------------------------------------------
# Shared executor
# ---------------------------------------------------------------------------

_EXECUTOR: ThreadPoolExecutor | None = None


def _get_executor() -> ThreadPoolExecutor:
    """Return the shared executor for LLM hook calls.

    A single executor is reused across calls: spawning a thread per
    hook invocation costs 10-50ms, which is wasteful for what is
    typically a handful of calls per context build.
    """
    global _EXECUTOR  # pylint: disable=global-statement
    if _EXECUTOR is None:
        _EXECUTOR = ThreadPoolExecutor(
            max_workers=2,
            thread_name_prefix="summarizer",
        )
    return _EXECUTOR


# ---------------------------------------------------------------------------
# Main class
# ---------------------------------------------------------------------------


class ContextSummarizer:
    """Hybrid AST + optional-LLM summarizer.

    Usage::

        summarizer = ContextSummarizer()
        summary = summarizer.summarize("src/foo.py", source_code)

    With an LLM hook::

        def my_hook(path: str, content: str) -> str:
            return call_my_local_llm(f"Summarize {path}:\\n{content}")

        cfg = SummarizerConfig(use_llm=True, timeout_s=3.0)
        summarizer = ContextSummarizer(config=cfg, summarizer_fn=my_hook)
    """

    def __init__(
        self,
        config: SummarizerConfig | None = None,
        summarizer_fn: SummarizerFn | None = None,
    ) -> None:
        self._config = config or SummarizerConfig()
        self._hook = summarizer_fn
        self._logger = LoggerManager.get_logger(__name__)

    @property
    def config(self) -> SummarizerConfig:
        """Read-only access to the configuration."""
        return self._config

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def summarize(self, path: str, content: str) -> ContextSummary:
        """Produce a `ContextSummary` for `content`.

        Never raises. On any failure, returns a minimal summary with
        the path preserved and `fallback_reason` set.

        Order of attempts:
            1. LLM hook (if use_llm and hook provided) — under timeout
            2. AST extraction
            3. Regex fallback
            4. Empty summary (path-only)
        """
        if not content or not content.strip():
            return ContextSummary(
                path=path,
                fallback_reason="empty_content",
            )

        if self._should_use_llm():
            llm_summary = self._try_llm(path, content)
            if llm_summary is not None:
                return llm_summary

        return self._summarize_with_fallbacks(path, content)

    # ------------------------------------------------------------------
    # LLM path
    # ------------------------------------------------------------------

    def _should_use_llm(self) -> bool:
        return self._config.use_llm and self._hook is not None

    def _try_llm(self, path: str, content: str) -> ContextSummary | None:
        """Attempt LLM summarization. Returns None on any failure.

        The hook returns a free-form string. We use it as the module
        docstring slot and mark `is_llm_generated=True`. Structural
        fields (imports, classes, functions) are still extracted via
        AST so downstream consumers keep stable metadata.
        """
        if self._hook is None:
            return None
        future = _get_executor().submit(self._hook, path, content)
        try:
            text = future.result(timeout=self._config.timeout_s)
        except FuturesTimeout:
            self._logger.warning(
                "Summarizer LLM hook timed out after %.2fs for %s",
                self._config.timeout_s,
                path,
            )
            # Note: we do NOT cancel — the thread is orphaned but the
            # result is discarded.
            return None
        except Exception as exc:  # noqa: BLE001 — hook is user code
            self._logger.warning(
                "Summarizer LLM hook failed for %s: %s", path, exc
            )
            return None

        if not isinstance(text, str) or not text.strip():
            self._logger.warning(
                "Summarizer LLM hook returned invalid output for %s", path
            )
            return None

        # Structural metadata from AST (best-effort; on failure, empty).
        base = extract_ast(path, content, self._config.max_doc_chars)
        if base.fallback_reason is not None:
            # AST failed, but LLM succeeded: we still return the LLM
            # text and keep the AST failure reason for diagnostics.
            return ContextSummary(
                path=path,
                module_doc=self._truncate(text.strip()),
                is_llm_generated=True,
                fallback_reason=base.fallback_reason,
            )

        return ContextSummary(
            path=path,
            imports=base.imports,
            classes=base.classes,
            functions=base.functions,
            module_doc=self._truncate(text.strip()),
            is_llm_generated=True,
            fallback_reason=None,
        )

    # ------------------------------------------------------------------
    # Deterministic path
    # ------------------------------------------------------------------

    def _summarize_with_fallbacks(
        self, path: str, content: str
    ) -> ContextSummary:
        """AST first, then regex, then empty — never raises."""
        ast_result = extract_ast(path, content, self._config.max_doc_chars)
        if ast_result.fallback_reason is None:
            return ast_result

        regex_result = extract_regex(
            path, content, self._config.max_doc_chars
        )
        if regex_result is not None:
            return ContextSummary(
                path=path,
                imports=regex_result.imports,
                classes=regex_result.classes,
                functions=regex_result.functions,
                module_doc=regex_result.module_doc,
                fallback_reason="ast_failed",
            )

        # Everything failed → minimal summary, path preserved.
        return ContextSummary(
            path=path,
            fallback_reason="ast_failed",
        )

    # ------------------------------------------------------------------
    # Utilities
    # ------------------------------------------------------------------

    def _truncate(self, value: str | None) -> str | None:
        """Truncate a docstring to `max_doc_chars`, with an ellipsis."""
        if value is None:
            return None
        value = value.strip()
        if not value:
            return None
        limit = self._config.max_doc_chars
        if len(value) <= limit:
            return value
        return value[: limit - 1].rstrip() + "…"
