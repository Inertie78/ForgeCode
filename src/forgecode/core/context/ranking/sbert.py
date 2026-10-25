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

Bloc 7, chantier 5 (D-REF-1 à 5) :
- Le chemin **par défaut** (pas de ``model_factory``, pas d'``embedder``
  injecté) utilise ``SentenceEmbedder`` en interne : cache unifié,
  validation de dimension (D-EMB-4/8), une seule source de vérité.
- Le chemin **legacy** (``model_factory`` injecté) conserve le
  comportement bloc 6 (appel direct au modèle, pas de validation de
  dimension) pour ne pas casser les tests existants. Il sera supprimé
  au bloc 8 quand les tests seront adaptés à ``SentenceEmbedder``.
- Le chemin **injection directe** (``embedder=`` fourni) utilise
  l'embedder tel quel.
"""

from __future__ import annotations

from functools import lru_cache

from typing import Any, Callable

import numpy as np

from forgecode.core.logger import LoggerManager

from ...embedding import SentenceEmbedder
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

    **Déprécié (bloc 7, chantier 5)** : ``SentenceEmbedder`` gère
    désormais son propre cache de modèles via son ``_ensure_model()``.
    Cette façade est **conservée** jusqu'au bloc 8 pour ne pas casser
    les tests existants
    (``test_context_ranking_sbert.py::TestModelCaching``). Elle sera
    supprimée au bloc 8, quand ces tests seront adaptés.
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

    Trois chemins d'encodage (bloc 7, chantier 5) :

    - **embedder injecté** : utilise l'embedder tel quel.
    - **model_factory injecté** (legacy bloc 6) : appelle directement
      le modèle, sans passer par ``SentenceEmbedder``. Comportement
      identique au bloc 6.
    - **défaut** : utilise ``SentenceEmbedder`` (cache unifié,
      validation de dimension D-EMB-4/8).
    """

    def __init__(
        self,
        reader: FileReader,
        summarizer: ContextSummarizer,
        config: SBERTConfig | None = None,
        model_factory: Callable[[str, str | None, bool], Any] | None = None,
        *,
        embedder: SentenceEmbedder | None = None,
    ) -> None:
        """Initialize the ranker.

        Args:
            reader: Object with a `read(path) -> str` method.
            summarizer: A ContextSummarizer used to condense files.
            config: SBERT config (model, cache folder, etc.). If
                None, defaults from `SBERTConfig` are used.
            model_factory: **Legacy** (bloc 6 API). Adapter appelé avec
                (model_name, cache_folder, local_files_only). Conservé
                pour compat ; sera supprimé au bloc 8. Mutuellement
                exclusif avec ``embedder``.
            embedder: ``SentenceEmbedder`` injecté (L1, nouveau). Si
                fourni, ``model_factory`` est ignoré. Si ni l'un ni
                l'autre ne sont fournis, un ``SentenceEmbedder`` est
                construit avec la config et le cache de modèles.

        Raises:
            ValueError: si ``embedder`` et ``model_factory`` sont
                fournis simultanément, ou si le modèle de la config
                est inconnu (D-EMB-8).
        """
        if embedder is not None and model_factory is not None:
            raise ValueError(
                "SBERTRanker: 'embedder' et 'model_factory' sont "
                "mutuellement exclusifs."
            )

        self._reader = reader
        self._summarizer = summarizer
        self._config = config or SBERTConfig()
        self._logger = LoggerManager.get_logger(__name__)

        self._embedder: SentenceEmbedder | None
        self._legacy_encoder: Callable[[list[str]], np.ndarray] | None

        if embedder is not None:
            # Chemin 1 : embedder injecté directement.
            self._embedder = embedder
            self._legacy_encoder = None
        elif model_factory is not None:
            # Chemin 2 : legacy bloc 6, appel direct au modèle.
            self._embedder = None
            self._legacy_encoder = self._build_legacy_encoder(model_factory)
        else:
            # Chemin 3 : SentenceEmbedder par défaut (cache unifié).
            self._embedder = self._build_embedder()
            self._legacy_encoder = None

    @property
    def config(self) -> SBERTConfig:
        return self._config

    @property
    def embedder(self) -> SentenceEmbedder | None:
        """L'embedder interne si le chemin par défaut est utilisé."""
        return self._embedder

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

        texts = [text for _, text in summaries]
        try:
            file_embeddings, query_embedding = self._encode(texts, query)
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
    # Encodage (dispatch legacy / moderne)
    # ------------------------------------------------------------------

    def _encode(
        self,
        texts: list[str],
        query: str,
    ) -> tuple[np.ndarray, np.ndarray]:
        """Encode les résumés et la requête, quel que soit le chemin."""
        if self._legacy_encoder is not None:
            return (
                self._legacy_encoder(texts),
                self._legacy_encoder([query])[0],
            )
        assert self._embedder is not None
        return (
            self._embedder.embed(texts),
            self._embedder.embed([query])[0],
        )

    # ------------------------------------------------------------------
    # Construction des encodeurs
    # ------------------------------------------------------------------

    def _build_embedder(self) -> SentenceEmbedder:
        """Construit le ``SentenceEmbedder`` interne (chemin par défaut).

        Délègue à ``_cached_default_model_factory`` pour préserver la
        compat avec les tests existants
        (``TestModelCaching`` patche ``_default_model_factory``).
        """
        cache = self._config.resolved_cache_folder
        local = self._config.local_files_only

        def _adapted_default(model_name: str) -> Any:
            return _cached_default_model_factory(model_name, cache, local)

        return SentenceEmbedder(
            model_name=self._config.model,
            cache_folder=cache,
            local_files_only=local,
            model_factory=_adapted_default,
        )

    def _build_legacy_encoder(
        self,
        model_factory: Callable[[str, str | None, bool], Any],
    ) -> Callable[[list[str]], np.ndarray]:
        """Construit un encodeur legacy (compat bloc 6).

        Appelle la factory directement (pas de ``SentenceEmbedder``),
        avec les mêmes kwargs que l'ancien ``SBERTRanker``. Lazy : la
        factory n'est appelée qu'au premier ``encode``.
        """
        cache = self._config.resolved_cache_folder
        local = self._config.local_files_only
        model_holder: list[Any] = []

        def _get_model() -> Any:
            if not model_holder:
                model_holder.append(
                    model_factory(self._config.model, cache, local)
                )
            return model_holder[0]

        def _encode(texts: list[str]) -> np.ndarray:
            raw = _get_model().encode(
                texts,
                batch_size=32,
                show_progress_bar=False,
                convert_to_numpy=True,
            )
            return np.asarray(raw, dtype=np.float32)

        return _encode

    # ------------------------------------------------------------------
    # Internals (inchangés)
    # ------------------------------------------------------------------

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
