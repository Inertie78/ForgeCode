# core/context/ranking/sbert.py

"""SBERT ranker — semantic ranking via sentence-transformers.

Encodes file *summaries* (not raw content) and the user query with
a SentenceTransformer model, then ranks files by cosine similarity.

Why summaries (D-SBERT-4):
- all-MiniLM-L6-v2 has a 512-token limit; most source files exceed it.
- Truncating loses information; chunking + averaging is complex.
- The ContextSummarizer (Bloc 6, chantier 1) already produces a
  compact structural summary (~200-500 tokens) that fits.
- Encoding 500 tokens is ~20x cheaper than encoding 10,000.

Dependencies:
- Requires `sentence-transformers`. If missing, `__init__` raises
  ImportError with a clear message (D-SBERT-2).
- Model is loaded lazily at first `rank()` (D-SBERT-9).
"""

from __future__ import annotations

from functools import lru_cache

from typing import Any, Callable

import numpy as np

from forgecode.core.logger import LoggerManager

from ..summarizer import ContextSummarizer
from .base import FileReader
from .config import SBERTConfig

# ---------------------------------------------------------------------------
# Default model factory
# ---------------------------------------------------------------------------


def _default_model_factory(
    model_name: str,
    cache_folder: str | None,
    local_files_only: bool = True,
) -> Any:
    """Load a SentenceTransformer, raising ImportError if absent.

    Imported lazily so that `import forgecode...` does not require
    sentence-transformers (D-SBERT-2: explicit failure at construction).

    If `local_files_only` is True (default), no network call to
    HuggingFace is made: the model must already be in `cache_folder`
    (D-SBERT-OFFLINE).
    """
    try:
        from sentence_transformers import SentenceTransformer  # noqa: PLC0415
    except ImportError as exc:
        raise ImportError(
            "SBERTRanker requires sentence-transformers. "
            "Install with: pip install -e '.[semantic]'"
        ) from exc

    kwargs: dict[str, Any] = {"local_files_only": local_files_only}
    if cache_folder:
        kwargs["cache_folder"] = cache_folder

    return SentenceTransformer(model_name, **kwargs)

@lru_cache(maxsize=4)
def _cached_default_model_factory(
    model_name: str,
    cache_folder: str | None,
    local_files_only: bool = True,
) -> Any:
    """Cached wrapper around `_default_model_factory`.

    Two rankers using the same model (e.g. `sbert` and `hybrid` when
    both are benchmarked) must share the same `SentenceTransformer`
    instance: loading is expensive (~30s for a 100MB model) and
    holding two copies wastes GPU VRAM.

    `maxsize=4` covers the realistic case of 2-3 models benchmarked
    in one process (e.g. MiniLM + mpnet for D-RANK-4). Set it higher
    if you benchmark many models in a single process.

    Cache key is `(model_name, cache_folder, local_files_only)`:
    - Two `SBERTRanker` instances with the same config share the model.
    - Changing `cache_folder` or `local_files_only` yields a new entry.
    - Custom `model_factory` in tests bypasses this cache entirely.

    Note: `lru_cache` holds a strong reference to the returned model.
    The cache is cleared on process exit. To force-clear during tests:
    `_cached_default_model_factory.cache_clear()`.
    """
    return _default_model_factory(
        model_name, cache_folder, local_files_only,
    )

# ---------------------------------------------------------------------------
# Ranker
# ---------------------------------------------------------------------------


class SBERTRanker:
    """Semantic ranker using sentence-transformers.

    For each candidate file:
    1. Read its content via `reader`.
    2. Summarize it via `summarizer.summarize(path, content).to_prompt()`.
    3. Encode the summary with the SBERT model.
    4. Compute cosine similarity with the query embedding.

    Files whose summary is empty or unreadable are skipped. The
    result honors the FileRanker contract: descending score, ties
    broken by ascending path, scores strictly > 0.
    """

    def __init__(
        self,
        reader: FileReader,
        summarizer: ContextSummarizer,
        config: SBERTConfig | None = None,
        model_factory: Callable[[str, str | None, bool], Any] | None = None,
    ) -> None:
        """Initialize the ranker.

        Args:
            reader: Object with a `read(path) -> str` method.
            summarizer: A ContextSummarizer used to condense files.
            config: SBERT config (model, cache folder, etc.). If
                None, defaults from `SBERTConfig` are used.
            model_factory: Override for testing. Called lazily with
                (model_name, cache_folder, local_files_only) and must
                return an object with an `encode(texts, ...)` method
                returning a 2D numpy array (shape [n_texts, dim]).
                If None (the default), a process-wide cache is used
                (`_cached_default_model_factory`), so two rankers
                with the same config share the same model instance.
        """
        self._reader = reader
        self._summarizer = summarizer
        self._config = config or SBERTConfig()
        self._model_factory = model_factory or _cached_default_model_factory
        self._model: Any = None
        self._logger = LoggerManager.get_logger(__name__)

    @property
    def config(self) -> SBERTConfig:
        return self._config

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def rank(
        self,
        files: list[str],
        root: str,
        query: str,
    ) -> list[tuple[str, float]]:
        """Rank `files` against `query` using SBERT cosine similarity."""
        del root  # not used: reader is expected to be sandboxed already

        if not files or not query.strip():
            return []

        summaries: list[tuple[str, str]] = self._collect_summaries(files)
        if not summaries:
            return []

        model = self._get_model()

        texts = [text for _, text in summaries]
        try:
            file_embeddings = model.encode(
                texts,
                batch_size=32,
                show_progress_bar=False,
                convert_to_numpy=True,
            )
            query_embedding = model.encode(
                [query],
                batch_size=1,
                show_progress_bar=False,
                convert_to_numpy=True,
            )[0]
        except Exception as exc:  # noqa: BLE001 — model is external
            self._logger.warning("SBERT encoding failed: %s", exc)
            return []

        scores = self._cosine_similarities(file_embeddings, query_embedding)

        ranked: list[tuple[str, float]] = []
        for (path, _), score in zip(summaries, scores):
            if score > 0.0:
                ranked.append((path, float(score)))

        # Deterministic: score desc, path asc on ties.
        ranked.sort(key=lambda item: (-item[1], item[0]))
        return ranked

    # ------------------------------------------------------------------
    # Internals
    # ------------------------------------------------------------------

    def _get_model(self) -> Any:
        """Lazy-load the model on first use (D-SBERT-9)."""
        if self._model is None:
            self._logger.debug(
                "Loading SBERT model %r (cache=%s, local_files_only=%s)",
                self._config.model,
                self._config.resolved_cache_folder,
                self._config.local_files_only,
            )
            self._model = self._model_factory(
                self._config.model,
                self._config.resolved_cache_folder,
                self._config.local_files_only,
            )
        return self._model

    def _collect_summaries(
        self,
        files: list[str],
    ) -> list[tuple[str, str]]:
        """Read + summarize each file, skip empty/failed ones."""
        out: list[tuple[str, str]] = []
        for path in files:
            try:
                content = self._reader.read(path)
            except Exception as exc:  # noqa: BLE001 — reader is external
                self._logger.debug("SBERT: read failed for %s: %s", path, exc)
                continue

            if not content or not content.strip():
                continue

            summary = self._summarizer.summarize(path, content)
            text = summary.to_prompt()
            if not text.strip():
                continue

            out.append((path, text))

        return out

    @staticmethod
    def _cosine_similarities(
        file_embeddings: np.ndarray,
        query_embedding: np.ndarray,
    ) -> np.ndarray:
        """Return cosine similarity of each row vs the query.

        Both inputs are 2D/1D numpy arrays with matching last dim.
        Handles zero-norm vectors by returning 0 similarity.
        """
        file_norms = np.linalg.norm(file_embeddings, axis=1)
        query_norm = np.linalg.norm(query_embedding)

        denom = file_norms * query_norm
        # Avoid division by zero.
        denom = np.where(denom == 0.0, 1.0, denom)

        dots = file_embeddings @ query_embedding
        return dots / denom
