# memory/vector_store.py

"""Vector store persistant basé sur ChromaDB.

Stocke des embeddings ``(n, dim)`` float32 avec métadonnées, et expose
une recherche par similarité top-k.

Décisions structurantes (voir ``docs/suivi/bloc_7/chantier_2.md``) :

- **D-VS-1** : réutilise ``MemoryConfig`` (pas de ``VectorStoreConfig``
  séparée). Une seule source de vérité pour ``path``, ``collection``.
- **D-VS-2** : ``client_factory`` injectable (L1). Les tests n'utilisent
  **pas** ChromaDB (fake dict en mémoire). Un test d'intégration marqué
  ``@pytest.mark.integration`` couvre le vrai Chroma.
- **D-VS-3** : ``SearchHit.distance`` (ce que Chroma retourne) +
  ``property similarity = 1 - distance``. Pas de ``score`` ambigu.
- **D-VS-4** : ``vector: np.ndarray``, pas ``list[float]``.
- **D-VS-5** : ``get(id)`` inclus (CLI ``forge memory search`` en a
  besoin).
- **D-VS-6** : ``is_available()`` → ``find_spec("chromadb")``, ne
  charge rien.
- **D-VS-7** : pas de fallback no-op silencieux. ``add``/``search``/etc.
  lèvent ``RuntimeError`` explicite si Chroma absent (uniquement quand
  la factory par défaut est utilisée). La résilience vit dans
  ``MemoryManager`` (chantier 4).
- **D-VS-8** : extra ``[vector]`` séparé de ``[semantic]``.
- **D-VS-9** : ``clear()`` supprime et recrée la collection.
- **D-VS-10** : ``list_ids()`` ajouté (bloc 7, chantier 4) pour
  ``forge memory stats/prune``. Ne charge pas les vecteurs.
"""

from __future__ import annotations

import importlib.util
import logging
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable

import numpy as np

from .config import MemoryConfig

_logger = logging.getLogger(__name__)


# ----------------------------------------------------------------------
# HELPERS
# ----------------------------------------------------------------------

_CHROMA_MODULE: str = "chromadb"


def is_chromadb_installed() -> bool:
    """True si ``chromadb`` est importable (sans charger)."""
    return importlib.util.find_spec(_CHROMA_MODULE) is not None


def _unavailable_error() -> RuntimeError:
    """Erreur actionnable si ChromaDB absent."""
    return RuntimeError(
        "chromadb is not installed. "
        "Install with: pip install -e '.[vector]' "
        "or: pip install chromadb>=0.5"
    )


# ----------------------------------------------------------------------
# SEARCH HIT
# ----------------------------------------------------------------------


@dataclass(frozen=True)
class SearchHit:
    """Un résultat de recherche.

    Attributes:
        id: Identifiant de l'élément.
        distance: Distance retournée par Chroma. Pour une collection
            cosinus, ``0`` = identique, ``2`` = opposé. **Plus petit
            = plus proche.**
        metadata: Métadonnées associées (dict JSON-sérialisable).
    """

    id: str
    distance: float
    metadata: dict[str, Any]

    @property
    def similarity(self) -> float:
        """Similarité cosinus dans ``[-1, 1]`` (``1 - distance``).

        Utile pour l'affichage humain ou le tri descendant, mais la
        valeur de référence pour le tri reste ``distance`` (Chroma).
        """
        return 1.0 - self.distance


# ----------------------------------------------------------------------
# VECTOR STORE
# ----------------------------------------------------------------------


class VectorStore:
    """Wrapper persistant autour de ChromaDB.

    Utilisation :

        store = VectorStore()
        store.add("id1", np.array([0.1, 0.2, ...]), {"agent": "x"})
        hits = store.search(query_vec, top_k=5)

    Le client Chroma n'est instancié qu'au premier appel (lazy).
    """

    def __init__(
        self,
        config: MemoryConfig | None = None,
        *,
        client_factory: Callable[[Path], Any] | None = None,
    ) -> None:
        """Configure le store. **Ne charge PAS ChromaDB.**

        Args:
            config: Configuration mémoire (path, collection). ``None``
                → ``MemoryConfig()`` (défauts).
            client_factory: Fabrique injectable (L1). Reçoit un ``Path``
                (le répertoire de persistance) et retourne un client
                Chroma-like. Par défaut : ``chromadb.PersistentClient``.
        """
        self._config = config or MemoryConfig()
        self._uses_default_factory = client_factory is None
        self._client_factory = client_factory or self._default_factory
        self._client: Any | None = None  # lazy
        self._collection: Any | None = None  # lazy

    # ------------------------------------------------------------------
    # PROPRIÉTÉS
    # ------------------------------------------------------------------

    @property
    def config(self) -> MemoryConfig:
        """Configuration utilisée par ce store."""
        return self._config

    # ------------------------------------------------------------------
    # DISPONIBILITÉ (ne charge rien)
    # ------------------------------------------------------------------

    def is_available(self) -> bool:
        """True si ChromaDB est installé ou si une factory est injectée.

        **Ne charge PAS le client.** Test rapide (find_spec), sans
        disque. Si un ``client_factory`` custom a été injecté, on le
        considère disponible (c'est à l'appelant de garantir).
        """
        if not self._uses_default_factory:
            return True
        return is_chromadb_installed()

    # ------------------------------------------------------------------
    # ÉCRITURE
    # ------------------------------------------------------------------

    def add(
        self,
        id: str,  # pylint: disable=redefined-builtin
        vector: np.ndarray,
        metadata: dict[str, Any],
    ) -> None:
        """Ajoute ou met à jour un élément.

        Args:
            id: Identifiant unique.
            vector: Embedding ``(dim,)`` float32.
            metadata: Métadonnées JSON-sérialisables.

        Raises:
            RuntimeError: si ChromaDB absent (factory par défaut).
            ValueError: si ``vector`` n'a pas la bonne forme.
        """
        self.add_batch([(id, vector, metadata)])

    def add_batch(
        self,
        items: list[tuple[str, np.ndarray, dict[str, Any]]],
    ) -> None:
        """Ajoute ou met à jour plusieurs éléments.

        Args:
            items: Liste de ``(id, vector, metadata)``.

        Raises:
            RuntimeError: si ChromaDB absent (factory par défaut).
            ValueError: si un ``vector`` est mal formé.
        """
        if not items:
            return

        ids = [item[0] for item in items]
        embeddings = [self._check_vector(item[1]) for item in items]
        metadatas = [item[2] for item in items]

        collection = self._ensure_collection()
        collection.upsert(
            ids=ids,
            embeddings=embeddings,
            metadatas=metadatas,
        )

    def delete(self, id: str) -> None: # pylint: disable=redefined-builtin
        """Supprime un élément par id. No-op si absent.

        Raises:
            RuntimeError: si ChromaDB absent (factory par défaut).
        """
        collection = self._ensure_collection()
        collection.delete(ids=[id])

    def clear(self) -> None:
        """Vide la collection (drop + recreate, D-VS-9).

        Raises:
            RuntimeError: si ChromaDB absent (factory par défaut).
        """
        client = self._ensure_client()

        try:
            client.delete_collection(name=self._config.vector_store_collection)
        except Exception:  # noqa: BLE001 - collection absente ou client capricieux
            _logger.debug(
                "delete_collection failed (may not exist), continuing",
                exc_info=True,
            )

        self._collection = None  # force recreate au prochain accès

    # ------------------------------------------------------------------
    # LECTURE
    # ------------------------------------------------------------------

    def search(
        self,
        vector: np.ndarray,
        top_k: int = 5,
    ) -> list[SearchHit]:
        """Recherche les ``top_k`` éléments les plus proches.

        Args:
            vector: Embedding requête ``(dim,)`` float32.
            top_k: Nombre de résultats.

        Returns:
            Liste de ``SearchHit`` triée par ``distance`` croissante
            (plus proche d'abord). Vide si la collection est vide.

        Raises:
            ValueError: si ``top_k < 1`` ou ``vector`` mal formé.
            RuntimeError: si ChromaDB absent (factory par défaut).
        """
        if top_k < 1:
            raise ValueError(f"top_k doit être >= 1, reçu {top_k}.")

        query = self._check_vector(vector)
        collection = self._ensure_collection()

        result = collection.query(
            query_embeddings=[query],
            n_results=top_k,
        )

        # Chroma retourne des listes imbriquées (batch de queries)
        ids = result.get("ids", [[]])[0]
        distances = result.get("distances", [[]])[0]
        metadatas = result.get("metadatas", [[]])[0] or [None] * len(ids)

        return [
            SearchHit(
                id=hit_id,
                distance=float(dist),
                metadata=dict(meta) if meta is not None else {},
            )
            for hit_id, dist, meta in zip(ids, distances, metadatas)
        ]

    def get(self, id: str) -> SearchHit | None: # pylint: disable=redefined-builtin
        """Récupère un élément par id.

        Returns:
            ``SearchHit`` (distance = 0.0 par convention, car ce n'est
            pas une recherche) ou ``None`` si absent.

        Raises:
            RuntimeError: si ChromaDB absent (factory par défaut).
        """
        collection = self._ensure_collection()

        result = collection.get(ids=[id], include=["metadatas"])

        ids = result.get("ids", [])
        if not ids:
            return None

        metadatas = result.get("metadatas", [None])
        metadata = metadatas[0] if metadatas else None

        return SearchHit(
            id=ids[0],
            distance=0.0,
            metadata=dict(metadata) if metadata is not None else {},
        )

    def list_ids(self) -> list[tuple[str, dict[str, Any]]]:
        """Liste tous les ``(id, metadata)`` du store.

        Utile pour ``prune`` / ``stats``. **Ne retourne pas les
        vecteurs** (coûteux et inutiles pour l'inspection).

        Returns:
            Liste de ``(id, metadata)`` triée par id croissant
            (déterministe).

        Raises:
            RuntimeError: si ChromaDB absent (factory par défaut).
        """
        collection = self._ensure_collection()

        result = collection.get(include=["metadatas"])

        ids = result.get("ids", [])
        metadatas = result.get("metadatas", [None] * len(ids))

        pairs: list[tuple[str, dict[str, Any]]] = []
        for item_id, meta in zip(ids, metadatas):
            metadata = dict(meta) if meta is not None else {}
            pairs.append((item_id, metadata))

        pairs.sort(key=lambda x: x[0])
        return pairs

    def count(self) -> int:
        """Nombre d'éléments dans la collection.

        Raises:
            RuntimeError: si ChromaDB absent (factory par défaut).
        """
        collection = self._ensure_collection()
        return int(collection.count())

    # ------------------------------------------------------------------
    # INTERNES
    # ------------------------------------------------------------------

    def _ensure_client(self) -> Any:
        """Instancie le client Chroma au premier appel (lazy).

        Vérifie la présence de ChromaDB **uniquement** si la factory
        par défaut est utilisée. Une factory injectée (test) est
        responsable de sa propre disponibilité.
        """
        if self._client is None:
            if self._uses_default_factory and not is_chromadb_installed():
                raise _unavailable_error()
            path = Path(self._config.vector_store_path)
            path.mkdir(parents=True, exist_ok=True)
            self._client = self._client_factory(path)
        return self._client

    def _ensure_collection(self) -> Any:
        """Récupère ou crée la collection au premier appel (lazy)."""
        if self._collection is None:
            client = self._ensure_client()
            self._collection = client.get_or_create_collection(
                name=self._config.vector_store_collection,
                metadata={"hnsw:space": "cosine"},
            )
        return self._collection

    def _check_vector(self, vector: np.ndarray) -> list[float]:
        """Valide et convertit un vecteur pour Chroma."""
        if not isinstance(vector, np.ndarray):
            raise ValueError(
                f"vector doit être un np.ndarray, reçu {type(vector).__name__}."
            )
        if vector.ndim != 1:
            raise ValueError(
                f"vector doit être 1D, reçu {vector.ndim}D "
                f"(shape={vector.shape})."
            )
        return vector.astype(np.float32).tolist()

    def _default_factory(self, path: Path) -> Any:
        """Factory par défaut : ``chromadb.PersistentClient``."""
        import chromadb  # pylint: disable=import-error
        from chromadb.config import Settings  # pylint: disable=import-error

        return chromadb.PersistentClient(
            path=str(path),
            settings=Settings(anonymized_telemetry=False),
        )
