# models/backends/ollama/call_adapter.py

from __future__ import annotations

import asyncio
from typing import Any, Optional

from forgecode.models.core.metrics import CallMetrics, MetricsCollector
from forgecode.models.core.vram_sampler import VramSampler


# Fallback si aucun timeout n'est fourni explicitement.
DEFAULT_ADAPTER_TIMEOUT = 330.0
DEFAULT_EMBEDDING_TIMEOUT = 60.0

def _coerce_int(value: Any) -> int:
    """
    Convertit une valeur en int de manière sûre.

    Accepte : int, float, str convertible, bool.
    Refuse : None, objets non convertibles.

    Retourne 0 si la conversion échoue.
    """
    if value is None:
        return 0
    if isinstance(value, bool):
        return int(value)
    if isinstance(value, int):
        return value
    if isinstance(value, float):
        return int(value)
    if isinstance(value, str):
        try:
            return int(value)
        except ValueError:
            return 0
    return 0


def _extract_tokens(res: Any) -> tuple[int, int]:
    """
    Extrait (prompt_tokens, completion_tokens) depuis une réponse Ollama.

    Supporte :
        - objet ChatResponse (pydantic v2) → attributs
        - dict (JSON brut) → clés
        - objet avec .get() → fallback

    Retourne (0, 0) si aucun n'est disponible.
    """
    if res is None:
        return 0, 0

    # Cas 1 : objet avec attributs (ChatResponse)
    if hasattr(res, "prompt_eval_count") or hasattr(res, "eval_count"):
        prompt = getattr(res, "prompt_eval_count", 0)
        completion = getattr(res, "eval_count", 0)
        return _coerce_int(prompt), _coerce_int(completion)

    # Cas 2 : dict
    if isinstance(res, dict):
        prompt = res.get("prompt_eval_count", 0)
        completion = res.get("eval_count", 0)
        return _coerce_int(prompt), _coerce_int(completion)

    # Cas 3 : objet avec .get() mais pas dict
    get_method = getattr(res, "get", None)
    if callable(get_method):
        try:
            prompt = get_method("prompt_eval_count", 0)
            completion = get_method("eval_count", 0)
            return _coerce_int(prompt), _coerce_int(completion)
        except (TypeError, ValueError):
            pass

    return 0, 0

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

        # Tokens : Ollama les expose soit en attributs (ChatResponse),
        # soit en clés de dict (raw JSON).
        prompt_tokens, completion_tokens = _extract_tokens(res)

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
