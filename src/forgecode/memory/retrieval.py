# memory/retrieval.py

"""Retriever de mémoire long-terme (chantier 3 du bloc 7).

Combine ``SentenceEmbedder`` et ``VectorStore`` pour une recherche
sémantique top-k et expose ``remember`` / ``search`` / ``forget`` au
reste du système.

Décisions structurantes (voir ``docs/suivi/bloc_7/chantier_3.md``) :

- **D-RET-1** : injection stricte des deux deps
  (``embedder``, ``store``). Pas de construction interne.
- **D-RET-2** : ``remember`` génère l'id (``uuid4().hex``).
  L'appelant n'invente pas d'id.
- **D-RET-3** : ``remember_with_id`` pour les cas où l'appelant a un
  id (import, migration).
- **D-RET-4** : ``is_available()`` = ``embedder.is_available() and
  store.is_available()``. Pas de flag caché.
- **D-RET-5** : **strict** (L4). ``search`` / ``remember`` / etc.
  lèvent ``RuntimeError`` si indisponible. La résilience vit dans
  ``MemoryManager`` (chantier 4).
- **D-RET-6** : ``search()`` sur corpus vide → ``[]`` (cas légitime,
  pas d'erreur).
- **D-RET-7** : le retriever ne gère pas la config. ``top_k`` par
  appel. ``MemoryConfig.top_k`` est le défaut côté ``MemoryManager``.
"""

from __future__ import annotations

from typing import Any, Protocol, runtime_checkable
from uuid import uuid4

import numpy as np

from .vector_store import SearchHit

# ----------------------------------------------------------------------
# PROTOCOLS (L1 : injection contre interface, pas contre implémentation)
# ----------------------------------------------------------------------


@runtime_checkable
class EmbedderProtocol(Protocol):
    """Contrat minimal d'un embedder de texte.

    ``SentenceEmbedder`` l'implémente. Les fakes de test aussi,
    structurellement.
    """

    def is_available(self) -> bool:
        """True si l'embedder peut être utilisé."""
        ...

    def embed(self, texts: list[str]) -> np.ndarray:
        """Embedde un batch de textes en ``(n, dim)`` float32."""
        ...


@runtime_checkable
class VectorStoreProtocol(Protocol):
    """Contrat minimal d'un vector store.

    ``VectorStore`` l'implémente. Les fakes de test aussi,
    structurellement.
    """

    def is_available(self) -> bool:
        """True si le store peut être utilisé."""
        ...

    def add(
        self,
        id: str,  # pylint: disable=redefined-builtin
        vector: np.ndarray,
        metadata: dict[str, Any],
    ) -> None:
        """Ajoute ou met à jour un élément."""

    def search(self, vector: np.ndarray, top_k: int = 5) -> list[SearchHit]:
        """Recherche les ``top_k`` éléments les plus proches."""
        ...

    def delete(self, id: str) -> None:  # pylint: disable=redefined-builtin
        """Supprime un élément par id."""

    def count(self) -> int:
        """Nombre d'éléments."""
        ...

    def list_ids(self) -> list[tuple[str, dict[str, Any]]]:
        """Liste les ``(id, metadata)`` du store."""
        ...

    def clear(self) -> None:
        """Vide le store."""

# ----------------------------------------------------------------------
# RETRIEVER
# ----------------------------------------------------------------------


class MemoryRetriever:
    """Recherche sémantique top-k sur la mémoire long-terme.

    Utilisation :

        retriever = MemoryRetriever(embedder, store)
        doc_id = retriever.remember("l'utilisateur préfère le thé", {})
        hits = retriever.search("boisson préférée", top_k=3)

    **Strict** : si l'embedder ou le store est indisponible, les
    méthodes d'écriture/lecture lèvent ``RuntimeError``. La résilience
    est gérée par ``MemoryManager``.
    """

    def __init__(
        self,
        embedder: EmbedderProtocol,
        store: VectorStoreProtocol,
    ) -> None:
        """Injecte les dépendances. **Ne charge rien.**

        Args:
            embedder: Embedder de texte → vecteur (Protocol L1).
            store: Store persistant de vecteurs (Protocol L1).
        """
        self._embedder = embedder
        self._store = store

    # ------------------------------------------------------------------
    # DISPONIBILITÉ
    # ------------------------------------------------------------------

    def is_available(self) -> bool:
        """True si l'embedder **et** le store sont disponibles.

        Ne charge rien : ``embedder.is_available()`` et
        ``store.is_available()`` sont lazy (find_spec).
        """
        return self._embedder.is_available() and self._store.is_available()

    # ------------------------------------------------------------------
    # ÉCRITURE
    # ------------------------------------------------------------------

    def remember(self, text: str, metadata: dict[str, Any]) -> str:
        """Embedde ``text``, le stocke, retourne l'id généré.

        Args:
            text: Contenu à mémoriser.
            metadata: Métadonnées JSON-sérialisables.

        Returns:
            L'id généré (``uuid4().hex``, 32 caractères hex).

        Raises:
            RuntimeError: si l'embedder ou le store est indisponible.
            ValueError: si l'embedding échoue.
        """
        doc_id = uuid4().hex
        self.remember_with_id(doc_id, text, metadata)
        return doc_id

    def remember_with_id(
        self,
        id: str,  # pylint: disable=redefined-builtin
        text: str,
        metadata: dict[str, Any],
    ) -> None:
        """Comme ``remember`` mais avec un id fourni par l'appelant.

        Utile pour l'import ou la migration de données existantes.

        Args:
            id: Identifiant unique (respecté tel quel).
            text: Contenu à mémoriser.
            metadata: Métadonnées JSON-sérialisables.

        Raises:
            RuntimeError: si l'embedder ou le store est indisponible.
        """
        self._ensure_available()
        vector = self._embed_one(text)
        self._store.add(id, vector, metadata)

    def forget(self, id: str) -> None:  # pylint: disable=redefined-builtin
        """Supprime un élément par id. No-op si absent.

        Args:
            id: Identifiant à supprimer.

        Raises:
            RuntimeError: si le store est indisponible.
        """
        self._ensure_store_available()
        self._store.delete(id)

    def clear(self) -> None:
        """Vide toute la mémoire.

        Raises:
            RuntimeError: si le store est indisponible.
        """
        self._ensure_store_available()
        self._store.clear()

    # ------------------------------------------------------------------
    # LECTURE
    # ------------------------------------------------------------------

    def search(self, query: str, top_k: int = 5) -> list[SearchHit]:
        """Recherche les ``top_k`` documents les plus proches.

        Args:
            query: Texte de requête.
            top_k: Nombre de résultats (défaut 5).

        Returns:
            Liste de ``SearchHit`` triée par distance croissante. Vide
            si le corpus est vide.

        Raises:
            RuntimeError: si l'embedder ou le store est indisponible.
            ValueError: si ``top_k < 1``.
        """
        self._ensure_available()
        query_vec = self._embed_one(query)
        return self._store.search(query_vec, top_k=top_k)

    def count(self) -> int:
        """Nombre de documents en mémoire.

        Raises:
            RuntimeError: si le store est indisponible.
        """
        self._ensure_store_available()
        return self._store.count()

    def list_ids(self) -> list[tuple[str, dict[str, Any]]]:
        """Liste les ``(id, metadata)`` du store (délègue au store).

        Utile pour le CLI ``forge memory stats/prune``.
        """
        self._ensure_store_available()
        return self._store.list_ids()

    # ------------------------------------------------------------------
    # INTERNES
    # ------------------------------------------------------------------

    def _embed_one(self, text: str) -> np.ndarray:
        """Embedde un seul texte et retourne un vecteur ``(dim,)``."""
        matrix = self._embedder.embed([text])
        return matrix[0]

    def _ensure_available(self) -> None:
        """Lève ``RuntimeError`` si l'embedder ou le store est KO."""
        if not self._embedder.is_available():
            raise RuntimeError(
                "SentenceEmbedder is not available. "
                "Install with: pip install -e '.[semantic]' "
                "or inject a working embedder."
            )
        if not self._store.is_available():
            raise RuntimeError(
                "VectorStore is not available. "
                "Install with: pip install -e '.[vector]' "
                "or inject a working store."
            )

    def _ensure_store_available(self) -> None:
        """Lève ``RuntimeError`` si le store est KO (pour forget/clear/count)."""
        if not self._store.is_available():
            raise RuntimeError(
                "VectorStore is not available. "
                "Install with: pip install -e '.[vector]' "
                "or inject a working store."
            )
