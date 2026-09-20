# models/backends/ollama/call_adapter.py

from __future__ import annotations

import asyncio
from typing import Any, Optional


# Fallback si aucun timeout n'est fourni explicitement.
DEFAULT_ADAPTER_TIMEOUT = 330.0
DEFAULT_EMBEDDING_TIMEOUT = 60.0


class OllamaCallAdapter:
    """
    Exécute les appels Ollama synchrones dans un thread.

    Objectifs :
    - ne jamais bloquer l'event loop ;
    - appliquer un timeout asyncio (ceinture de sécurité) ;
    - convertir les timeouts asyncio en TimeoutError classique.

    ⚠️ Important : le `wait_for` asyncio NE PEUT PAS interrompre un thread
    bloqué dans httpx. Le vrai timeout qui libère le thread est configuré
    sur le `ollama.Client` (voir `ollama_model.py`). Ce `wait_for` est une
    ceinture de sécurité supplémentaire côté event loop.
    """

    def __init__(
        self,
        timeout: float = DEFAULT_ADAPTER_TIMEOUT,
    ):
        self.timeout = timeout

    # ---------------------------------------------------------
    # CHAT
    # ---------------------------------------------------------

    async def run_chat(
        self,
        client: Any,
        payload: dict,
        timeout: Optional[float] = None,
    ) -> Any:
        """
        Exécute client.chat() dans un thread.

        Args:
            client: instance ollama.Client
            payload: arguments de client.chat()
            timeout: override du timeout par défaut (secondes)
        """
        effective_timeout = (
            timeout if timeout is not None else self.timeout
        )

        def _call() -> Any:
            return client.chat(**payload)

        try:
            return await asyncio.wait_for(
                asyncio.to_thread(_call),
                timeout=effective_timeout,
            )

        except asyncio.TimeoutError as exc:
            raise TimeoutError(
                "Ollama chat request timed out "
                f"after {effective_timeout:.0f} seconds."
            ) from exc

    # ---------------------------------------------------------
    # EMBEDDING
    # ---------------------------------------------------------

    async def run_embedding(
        self,
        client: Any,
        payload: dict,
        timeout: Optional[float] = None,
    ) -> Any:
        """
        Exécute client.embeddings() dans un thread.

        Les embeddings sont en général beaucoup plus rapides
        qu'un chat : on utilise un timeout plus court par défaut.
        """
        effective_timeout = (
            timeout
            if timeout is not None
            else min(self.timeout, DEFAULT_EMBEDDING_TIMEOUT)
        )

        def _call() -> Any:
            return client.embeddings(**payload)

        try:
            return await asyncio.wait_for(
                asyncio.to_thread(_call),
                timeout=effective_timeout,
            )

        except asyncio.TimeoutError as exc:
            raise TimeoutError(
                "Ollama embedding request timed out "
                f"after {effective_timeout:.0f} seconds."
            ) from exc
