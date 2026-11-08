# core/embedding.py

"""Embedder local basé sur sentence-transformers.

Primitive de calcul neutre (ni mémoire, ni ranking) : encode du texte
en vecteurs numpy. Utilisée par ``memory/retrieval.py`` (chantier 3) et
par ``context/ranking/sbert.py`` (refactor chantier 5).

Décisions structurantes (voir ``docs/suivi/bloc_7/chantier_1.md``) :

- **D-EMB-1** : lazy loading. Le modèle n'est instancié qu'au premier
  ``embed()``. ``is_available()`` ne charge rien.
- **D-EMB-2** : ``model_factory`` injectable (L1). Les tests n'ont
  jamais besoin de GPU, de disque, ou de réseau.
- **D-EMB-3** : ``cache_folder=None`` par défaut → laisse ``HF_HOME``
  décider. On n'invente pas un dossier custom pour un modèle tiers.
- **D-EMB-4** : ``embed()`` retourne ``np.ndarray`` ``(n, dim)``
  float32, jamais ``list[float]``. Pas de conversion inutile.
- **D-EMB-5** : pas de fallback silencieux. ``embed()`` lève
  ``RuntimeError`` explicite si indisponible. La résilience vit dans
  ``MemoryManager.remember_long_term()`` (chantier 4).
- **D-EMB-6** : un seul ``embed(texts)``, pas ``encode`` +
  ``encode_batch``. Une seule API batch, pas de divergence.
- **D-EMB-7** : ``local_files_only=True`` par défaut (cohérent avec
  ``SBERTRanker`` du bloc 6).
- **D-EMB-8** : modèle inconnu (``_MODEL_DIMS`` absent) →
  ``ValueError`` à la construction.
"""

from __future__ import annotations

import importlib.util
import logging
from pathlib import Path
from typing import Any, Callable, ClassVar

import numpy as np

_logger = logging.getLogger(__name__)


# ----------------------------------------------------------------------
# CONSTANTES
# ----------------------------------------------------------------------

DEFAULT_EMBEDDING_MODEL: str = "all-MiniLM-L6-v2"

_MODEL_DIMS: dict[str, int] = {
    "all-MiniLM-L6-v2": 384,
    "all-mpnet-base-v2": 768,
}

_ST_MODULE: str = "sentence_transformers"


# ----------------------------------------------------------------------
# HELPERS
# ----------------------------------------------------------------------


def is_sentence_transformers_installed() -> bool:
    """True si ``sentence_transformers`` est importable (sans charger)."""
    return importlib.util.find_spec(_ST_MODULE) is not None


# ----------------------------------------------------------------------
# EMBEDDER
# ----------------------------------------------------------------------


class SentenceEmbedder:
    """Encode du texte en vecteurs via sentence-transformers.

    Utilisation :

        embedder = SentenceEmbedder()
        vectors = embedder.embed(["hello", "world"])   # shape (2, 384)

    Le modèle est chargé au premier ``embed()``, pas à la construction.
    """

    _MODEL_DIMS: ClassVar[dict[str, int]] = _MODEL_DIMS

    def __init__(
        self,
        model_name: str = DEFAULT_EMBEDDING_MODEL,
        device: str = "cpu",
        cache_folder: Path | str | None = None,
        *,
        normalize: bool = True,
        local_files_only: bool = True,
        model_factory: Callable[[str], Any] | None = None,
    ) -> None:
        """Configure l'embedder. **Ne charge PAS le modèle.**

        Args:
            model_name: Nom du modèle sentence-transformers.
            device: ``cpu``, ``cuda``, ``mps``.
            cache_folder: Répertoire de cache du modèle. ``None`` →
                laisse ``SentenceTransformer`` décider (HF_HOME).
            normalize: Normalise les vecteurs en norme L2.
            local_files_only: Interdit tout appel réseau au chargement.
            model_factory: Fabrique injectable (L1). Reçoit ``model_name``
                et retourne un objet avec une méthode ``encode()``.
                Par défaut : ``SentenceTransformer(model_name)``.

        Raises:
            ValueError: si ``model_name`` est vide ou inconnu
                (D-EMB-8).
        """
        if not model_name or not model_name.strip():
            raise ValueError("model_name doit être non vide.")

        if model_name not in self._MODEL_DIMS:
            raise ValueError(
                f"Modèle inconnu : {model_name!r}. "
                f"Connus : {sorted(self._MODEL_DIMS)}. "
                f"Ajoutez-le à SentenceEmbedder._MODEL_DIMS si nécessaire."
            )

        self._model_name = model_name
        self._device = device
        self._cache_folder = (
            Path(cache_folder).expanduser().resolve()
            if cache_folder is not None
            else None
        )
        self._normalize = normalize
        self._local_files_only = local_files_only
        self._model_factory = model_factory or self._default_factory
        self._model: Any | None = None  # lazy

    # ------------------------------------------------------------------
    # PROPRIÉTÉS
    # ------------------------------------------------------------------

    @property
    def model_name(self) -> str:
        """Nom du modèle configuré."""
        return self._model_name

    @property
    def dim(self) -> int:
        """Dimension des vecteurs produits par ce modèle."""
        return self._MODEL_DIMS[self._model_name]

    @property
    def normalize(self) -> bool:
        """True si les vecteurs sont normalisés en L2."""
        return self._normalize

    @property
    def local_files_only(self) -> bool:
        """True si aucun appel réseau n'est autorisé au chargement."""
        return self._local_files_only

    @property
    def cache_folder(self) -> Path | None:
        """Répertoire de cache du modèle (``None`` = défaut HF)."""
        return self._cache_folder

    # ------------------------------------------------------------------
    # DISPONIBILITÉ (ne charge rien)
    # ------------------------------------------------------------------

    def is_available(self) -> bool:
        """True si sentence-transformers est installé.

        **Ne charge PAS le modèle.** Test rapide (find_spec), sans
        réseau ni disque.
        """
        return is_sentence_transformers_installed()

    # ------------------------------------------------------------------
    # EMBED (lazy)
    # ------------------------------------------------------------------

    def embed(self, texts: list[str]) -> np.ndarray:
        """Encode une liste de textes.

        Args:
            texts: Textes à encoder. Une liste vide est un cas
                légitime (retourne ``np.zeros((0, dim))``) — pas une
                erreur, pas un fallback.

        Returns:
            ``np.ndarray`` de shape ``(len(texts), dim)``, dtype
            ``float32``. Normalisé en L2 si ``normalize=True``.

        Raises:
            TypeError: si ``texts`` n'est pas une ``list``.
            RuntimeError: si ``sentence-transformers`` est absent.
                Message actionnable (indique le pip install).
        """
        if not isinstance(texts, list):
            raise TypeError(
                f"texts doit être une list, reçu {type(texts).__name__}."
            )

        if len(texts) == 0:
            return np.zeros((0, self.dim), dtype=np.float32)

        if not is_sentence_transformers_installed():
            raise RuntimeError(
                "sentence-transformers is not installed. "
                "Install with: pip install -e '.[semantic]' "
                "or: pip install sentence-transformers>=2.0"
            )

        model = self._ensure_model()
        raw = model.encode(
            texts,
            convert_to_numpy=True,
            normalize_embeddings=self._normalize,
        )
        array = np.asarray(raw, dtype=np.float32)

        if array.ndim == 1:
            # encode(["hello"]) peut retourner (dim,) selon les versions
            array = array.reshape(1, -1)

        if array.shape[1] != self.dim:
            raise RuntimeError(
                f"Modèle {self._model_name!r} a retourné des vecteurs "
                f"de dim {array.shape[1]}, attendu {self.dim}. "
                f"Vérifiez _MODEL_DIMS."
            )

        return array

    # ------------------------------------------------------------------
    # INTERNES
    # ------------------------------------------------------------------

    def _ensure_model(self) -> Any:
        """Charge le modèle au premier appel, puis le cache."""
        if self._model is None:
            _logger.debug(
                "Loading embedding model %s (device=%s, cache=%s)",
                self._model_name,
                self._device,
                self._cache_folder,
            )
            self._model = self._model_factory(self._model_name)
        return self._model

    def _default_factory(self, model_name: str) -> Any:
        """Factory par défaut : instancie ``SentenceTransformer``.

        Raises:
            RuntimeError: si ``sentence-transformers`` n'est pas
                installé. Message actionnable.
        """
        if not is_sentence_transformers_installed():
            raise RuntimeError(
                "sentence-transformers is not installed. "
                "Install with: pip install -e '.[semantic]' "
                "or: pip install sentence-transformers>=2.0"
            )

        # Import local : n'échoue que si on charge vraiment.
        from sentence_transformers import (
            SentenceTransformer,
        )

        kwargs: dict[str, Any] = {
            "device": self._device,
            "local_files_only": self._local_files_only,
        }
        if self._cache_folder is not None:
            kwargs["cache_folder"] = str(self._cache_folder)

        return SentenceTransformer(model_name, **kwargs)
