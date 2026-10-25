# memory/manager.py

"""Gestionnaire de mémoire agentique (court-terme + long-terme).

Le court-terme (``ShortTermMemory``) existe depuis le bloc 4. Le
long-terme (``MemoryRetriever``) est branché de manière **optionnelle**
au bloc 7 : si la config ou les deps sont absentes, ``long_term`` est
``None`` et ``MemoryManager`` fonctionne comme avant (zéro régression).

Décisions structurantes (voir ``docs/suivi/bloc_7/chantier_4.md``) :

- **D-MGR-1** : ``MemoryManager()`` sans argument = comportement
  court-terme seul. Rétrocompat stricte.
- **D-MGR-2** : ``MemoryManager(config=...)`` tente de construire le
  long-terme. Si les deps manquent → ``long_term = None`` + WARNING
  unique (pas de spam à chaque appel).
- **D-MGR-3** : ``retriever`` injectable (L1). Les tests injectent un
  fake.
- **D-MGR-4** : ``remember_long_term`` retourne ``str | None``.
  ``None`` = long-terme indisponible. **Jamais** de faux id.
- **D-MGR-5** : ``long_term`` est une **property** (pas d'attribut
  mutable). On ne remplace pas le retriever après construction.
"""

from __future__ import annotations

import logging

from ..core.embedding import SentenceEmbedder
from .config import MemoryConfig
from .retrieval import MemoryRetriever
from .short_term import ShortTermMemory
from .vector_store import VectorStore

_logger = logging.getLogger(__name__)


class MemoryManager:
    """Gère la mémoire court-terme et (optionnellement) long-terme.

    Utilisation :

        # Rétrocompat bloc 4 : court-terme seul.
        manager = MemoryManager()

        # Avec long-terme, config par défaut.
        manager = MemoryManager(config=MemoryConfig())
        doc_id = manager.remember_long_term("hello", {})

        # Avec retriever injecté (tests, custom).
        manager = MemoryManager(retriever=fake_retriever)

    Le long-terme est **strictement optionnel**. Si les deps
    (``sentence-transformers``, ``chromadb``) sont absentes,
    ``long_term`` est ``None`` et un WARNING unique est émis.
    """

    def __init__(
        self,
        config: MemoryConfig | None = None,
        *,
        short_term: ShortTermMemory | None = None,
        retriever: MemoryRetriever | None = None,
    ) -> None:
        """Initialise le manager.

        Args:
            config: Configuration mémoire. ``None`` → court-terme seul.
            short_term: Mémoire court-terme injectable (défaut :
                ``ShortTermMemory()``).
            retriever: Retriever long-terme injectable (L1). Si fourni,
                ``config`` est ignoré pour la construction du
                long-terme.

        Notes:
            - ``config=None`` et ``retriever=None`` → long-terme
              désactivé (rétrocompat D-MGR-1).
            - ``config`` fourni et ``retriever=None`` → tente
              ``SentenceEmbedder()`` + ``VectorStore(config)``. Si l'un
              des deux est indisponible → WARNING unique,
              ``long_term = None`` (D-MGR-2).
        """
        self._short_term = short_term if short_term is not None else ShortTermMemory()
        self._retriever: MemoryRetriever | None = None
        self._warned_unavailable: bool = False

        if retriever is not None:
            self._retriever = retriever
        elif config is not None:
            self._retriever = self._try_build_retriever(config)

    # ------------------------------------------------------------------
    # PROPRIÉTÉS
    # ------------------------------------------------------------------

    @property
    def short_term(self) -> ShortTermMemory:
        """Mémoire court-terme."""
        return self._short_term

    @property
    def long_term(self) -> MemoryRetriever | None:
        """Retriever long-terme, ou ``None`` si indisponible."""
        return self._retriever

    # ------------------------------------------------------------------
    # API RÉTROCOMPAT
    # ------------------------------------------------------------------

    def get_memory(self) -> ShortTermMemory:
        """Retourne la mémoire court-terme (API bloc 4, inchangée)."""
        return self._short_term

    # ------------------------------------------------------------------
    # API LONG-TERME
    # ------------------------------------------------------------------

    def remember_long_term(
        self,
        text: str,
        metadata: dict,
    ) -> str | None:
        """Mémorise ``text`` en long-terme.

        Args:
            text: Contenu à mémoriser.
            metadata: Métadonnées JSON-sérialisables.

        Returns:
            L'id généré, ou ``None`` si le long-terme est indisponible
            (D-MGR-4). **Jamais** de faux id.

        Raises:
            RuntimeError: si le retriever est présent mais qu'un appel
                échoue (Chroma corrompu, modèle absent). L'appelant
                peut décider de dégrader.
        """
        if self._retriever is None:
            self._warn_once(
                "long-term memory unavailable; remember_long_term returns None"
            )
            return None
        return self._retriever.remember(text, metadata)

    # ------------------------------------------------------------------
    # INTERNES
    # ------------------------------------------------------------------

    def _try_build_retriever(
        self,
        config: MemoryConfig,
    ) -> MemoryRetriever | None:
        """Tente de construire un retriever par défaut.

        Utilise ``is_available()`` comme filtre bon marché. Si OK,
        retourne le retriever ; sinon, WARNING unique + ``None``.
        """
        embedder = SentenceEmbedder()
        store = VectorStore(config=config)

        if not embedder.is_available():
            self._warn_once(
                "long-term memory disabled: SentenceEmbedder unavailable "
                "(pip install -e '.[semantic]')"
            )
            return None
        if not store.is_available():
            self._warn_once(
                "long-term memory disabled: VectorStore unavailable "
                "(pip install -e '.[vector]')"
            )
            return None

        return MemoryRetriever(embedder=embedder, store=store)

    def _warn_once(self, message: str) -> None:
        """Émet un WARNING au plus une fois par instance."""
        if not self._warned_unavailable:
            _logger.warning(message)
            self._warned_unavailable = True
