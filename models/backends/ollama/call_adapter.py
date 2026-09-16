# models/backends/ollama/call_adapter.py

from __future__ import annotations

import asyncio


class OllamaCallAdapter:
    """
    Exécute les appels Ollama synchrones dans un thread.

    Objectifs :
    - ne jamais bloquer l'event loop ;
    - appliquer un timeout ;
    - convertir les timeouts asyncio en TimeoutError classique.
    """

    def __init__(
        self,
        timeout: float = 300.0,
    ):
        self.timeout = timeout

    # ---------------------------------------------------------
    # CHAT
    # ---------------------------------------------------------

    async def run_chat(
        self,
        client,
        payload,
    ):
        """
        Exécute client.chat() dans un thread.
        """

        def _call():
            return client.chat(
                **payload
            )

        try:
            return await asyncio.wait_for(
                asyncio.to_thread(
                    _call
                ),
                timeout=self.timeout,
            )

        except asyncio.TimeoutError as exc:
            raise TimeoutError(
                "Ollama chat request timed out "
                f"after {self.timeout} seconds."
            ) from exc

    # ---------------------------------------------------------
    # EMBEDDING
    # ---------------------------------------------------------

    async def run_embedding(
        self,
        client,
        payload,
    ):
        """
        Exécute client.embeddings() dans un thread.
        """

        def _call():
            return client.embeddings(
                **payload
            )

        try:
            return await asyncio.wait_for(
                asyncio.to_thread(
                    _call
                ),
                timeout=self.timeout,
            )

        except asyncio.TimeoutError as exc:
            raise TimeoutError(
                "Ollama embedding request timed out "
                f"after {self.timeout} seconds."
            ) from exc
