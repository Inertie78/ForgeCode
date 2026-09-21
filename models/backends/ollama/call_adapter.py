# models/backends/ollama/call_adapter.py

from __future__ import annotations

import asyncio
from typing import Any, Optional

from models.core.metrics import CallMetrics, MetricsCollector
from models.core.vram_sampler import VramSampler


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

        # Métriques du dernier appel run_chat().
        # None tant qu'aucun appel n'a été instrumenté.
        self.last_metrics: Optional[CallMetrics] = None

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

        Retourne la réponse brute.
        Les métriques (latence, TTFT non mesuré ici, tokens, VRAM,
        RAM) sont stockées dans self.last_metrics.
        """
        effective_timeout = (
            timeout if timeout is not None else self.timeout
        )

        def _call() -> Any:
            return client.chat(**payload)

        collector = MetricsCollector()
        sampler = VramSampler()
        collector.start()
        sampler.start()

        try:
            res = await asyncio.wait_for(
                asyncio.to_thread(_call),
                timeout=effective_timeout,
            )
        except asyncio.TimeoutError as exc:
            raise TimeoutError(
                "Ollama chat request timed out "
                f"after {effective_timeout:.0f} seconds."
            ) from exc
        finally:
            # Snapshot VRAM/RAM (safe, jamais bloquant)
            snapshot = sampler.stop()
            collector.set_vram(
                snapshot.vram_baseline_mb,
                snapshot.vram_peak_mb,
            )
            collector.set_ram(
                snapshot.ram_baseline_mb,
                snapshot.ram_peak_mb,
            )

        # Tokens : Ollama les expose dans la réponse
        prompt_tokens = 0
        completion_tokens = 0
        if isinstance(res, dict):
            prompt_tokens = int(
                res.get("prompt_eval_count", 0) or 0
            )
            completion_tokens = int(
                res.get("eval_count", 0) or 0
            )

        collector.record_prompt_tokens(prompt_tokens)
        collector.record_completion_tokens(completion_tokens)

        self.last_metrics = collector.finish()
        return res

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

        Les embeddings ne sont PAS instrumentés (pas de tokens
        générés, pas de VRAM significative). self.last_metrics
        n'est pas modifié ici.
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
