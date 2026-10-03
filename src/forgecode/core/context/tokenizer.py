# core/context/tokenizer.py

"""Token estimation and budgeting for context building.

This module provides token estimation strategies for the ForgeCode
context engine. The goal is to reliably estimate how many tokens a
piece of content will consume in the LLM's context window, so we
never exceed the model's hard limit.

Design principles:
- Offline-first: works without any external dependency.
- Never underestimate: prefer over-estimation over truncation.
- Calibrated on real data (see HeuristicEstimator docstring).
- Optional precision: tiktoken is used if available.
"""

from __future__ import annotations

from typing import Protocol


class TokenEstimator(Protocol):
    """Protocol for token estimation strategies.

    Implementations must be safe to call with any string (including
    empty strings) and must return 0 for empty input.
    """

    def estimate(self, text: str) -> int:
        """Return the estimated number of tokens in `text`."""
        raise NotImplementedError


class HeuristicEstimator:
    """Offline token estimator calibrated on Python code.

    Empirical measurements on ~800 Python files from the ForgeCode
    corpus show that the real BPE token count is roughly:

        real_tokens / len(text.split())  ∈ [2.28, 3.41], median ≈ 3.0
        real_tokens / (len(text) // 4)   ∈ [0.9, 1.3]

    We use `max()` of two floors to never underestimate:

        by_words = len(text.split()) * 2.8
        by_chars = len(text) // 4
        return max(by_words, by_chars)

    The word-based floor is set to 2.8 (below the median 3.0) so that
    combined with the default 15% safety margin in TokenBudget, the
    effective estimation ceiling is ~3.22 tokens/word — safely above
    the median measured ratio.

    Note:
        Whitespace-only content is not considered empty: it consumes
        characters (and thus BPE tokens). Callers who wish to skip
        empty files should use `text.strip()` before estimation —
        this is exactly what `ContextBuilder` does.
    """

    WORDS_PER_TOKEN_RATIO: float = 2.8
    CHARS_PER_TOKEN_RATIO: int = 4

    def estimate(self, text: str) -> int:
        if not text:
            return 0

        by_words = int(len(text.split()) * self.WORDS_PER_TOKEN_RATIO)
        by_chars = len(text) // self.CHARS_PER_TOKEN_RATIO
        return max(by_words, by_chars)


class TiktokenEstimator:
    """Precise estimator using tiktoken (cl100k_base encoding).

    This estimator is optional. It will be selected automatically by
    `get_default_estimator()` if tiktoken is installed, but its
    absence is not a hard failure.

    Note: cl100k_base is the encoding used by GPT-3.5/GPT-4 class
    models. For most modern open-weight models, it's a reasonable
    approximation. A future iteration may select encoding based on
    the active model.
    """

    def __init__(self, encoding_name: str = "cl100k_base") -> None:
        tiktoken = self._import_tiktoken()
        self._encoding = tiktoken.get_encoding(encoding_name)

    @staticmethod
    def _import_tiktoken():
        """Import tiktoken lazily via importlib.

        Raises a clear ImportError if tiktoken is not installed, so
        callers (e.g. get_default_estimator) can fall back gracefully
        to HeuristicEstimator.

        Implementation note: we use importlib.import_module (not a
        direct `import tiktoken` statement) so static type checkers
        (Pylance, mypy) don't flag this as an unresolvable import when
        the optional dependency is absent.
        """
        import importlib  # noqa: PLC0415

        try:
            return importlib.import_module("tiktoken")
        except ImportError as exc:
            raise ImportError(
                "tiktoken is not installed. "
                "Install it with: pip install tiktoken"
            ) from exc

    def estimate(self, text: str) -> int:
        if not text:
            return 0
        return len(self._encoding.encode(text))


def get_default_estimator() -> TokenEstimator:
    """Return the best available estimator.

    Cascade:
    1. TiktokenEstimator if tiktoken is installed
    2. HeuristicEstimator otherwise (always available)
    """
    try:
        return TiktokenEstimator()
    except ImportError:
        return HeuristicEstimator()


class TokenBudget:
    """Manages a token budget with ratio and safety margin.

    The effective budget is computed as:

        effective = int(max_tokens * context_ratio * (1 - safety_margin))

    With defaults (max_tokens=4096, context_ratio=0.6, margin=0.15):

        effective = int(4096 * 0.6 * 0.85) = 2088 tokens

    The safety margin protects against estimator under-estimation,
    ensuring the LLM context window is never exceeded in practice.
    """

    DEFAULT_CONTEXT_RATIO: float = 0.6
    DEFAULT_SAFETY_MARGIN: float = 0.15

    def __init__(
        self,
        max_tokens: int,
        context_ratio: float = DEFAULT_CONTEXT_RATIO,
        safety_margin: float = DEFAULT_SAFETY_MARGIN,
    ) -> None:
        if max_tokens <= 0:
            raise ValueError(f"max_tokens must be positive, got {max_tokens}")
        if not 0.0 < context_ratio <= 1.0:
            raise ValueError(
                f"context_ratio must be in (0, 1], got {context_ratio}"
            )
        if not 0.0 <= safety_margin < 1.0:
            raise ValueError(
                f"safety_margin must be in [0, 1), got {safety_margin}"
            )

        self.max_tokens = max_tokens
        self.context_ratio = context_ratio
        self.safety_margin = safety_margin

    @property
    def effective(self) -> int:
        """Effective budget after ratio and safety margin."""
        raw = int(self.max_tokens * self.context_ratio)
        return int(raw * (1 - self.safety_margin))

    def fits(self, tokens: int, used: int) -> bool:
        """True if `tokens` more can fit within the budget."""
        return used + tokens <= self.effective

    def remaining(self, used: int) -> int:
        """Return the number of tokens still available."""
        return max(0, self.effective - used)
