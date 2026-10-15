# models/backends/llama_cpp/call_adapter.py

from __future__ import annotations

import asyncio
from typing import Optional

from forgecode.models.core.metrics import CallMetrics, MetricsCollector
from forgecode.models.core.vram_sampler import VramSampler

class LlamaCppCaller:
    """
    Exécute les appels llama.cpp dans un thread.

    Instrumente chaque appel run() avec des métriques :
        - latence totale
        - VRAM baseline / peak
        - RAM baseline / peak

    Les tokens ne sont PAS mesurés ici (la réponse brute ne les
    expose pas directement). Ils sont ajoutés par LlamaCppLLM.complete()
    qui enrichit last_metrics après parsing.
    """

    def __init__(self) -> None:
        # Métriques du dernier appel run().
        # None tant qu'aucun appel n'a été instrumenté.
        self.last_metrics: Optional[CallMetrics] = None

    async def run(self, fn, *args):
        """
        Exécute une fonction synchrone dans un thread.

        Stocke les métriques dans self.last_metrics
        (latence + VRAM + RAM, sans tokens).
        """
        collector = MetricsCollector()
        sampler = VramSampler()
        collector.start()
        sampler.start()

        try:
            result = await asyncio.to_thread(fn, *args)
        finally:
            snapshot = sampler.stop()
            collector.set_vram(
                snapshot.vram_baseline_mb,
                snapshot.vram_peak_mb,
            )
            collector.set_ram(
                snapshot.ram_baseline_mb,
                snapshot.ram_peak_mb,
            )

        self.last_metrics = collector.finish()
        return result

    async def run_stream(self, fn):
        """
        Exécute un générateur synchrone dans un thread
        et renvoie un flux asynchrone (vrai streaming).

        Instrumente :
            - latence totale
            - TTFT (time-to-first-token)
            - VRAM baseline / peak
            - RAM baseline / peak

        Les tokens ne sont PAS mesurés ici.
        """
        loop = asyncio.get_running_loop()
        queue: asyncio.Queue = asyncio.Queue()

        collector = MetricsCollector()
        sampler = VramSampler()
        collector.start()
        sampler.start()

        def _producer():
            try:
                for chunk in fn():
                    loop.call_soon_threadsafe(
                        queue.put_nowait, ("token", chunk)
                    )
            except Exception as e:
                loop.call_soon_threadsafe(
                    queue.put_nowait, ("error", e)
                )
            finally:
                loop.call_soon_threadsafe(
                    queue.put_nowait, ("done", None)
                )

        # Lancer le producteur dans un thread
        loop.run_in_executor(None, _producer)

        first_token = True

        try:
            while True:
                event_type, value = await queue.get()

                if event_type == "done":
                    break

                if event_type == "error":
                    raise value

                # Marquer le premier token (idempotent)
                if first_token:
                    collector.mark_first_token()
                    first_token = False

                yield value
        finally:
            snapshot = sampler.stop()
            collector.set_vram(
                snapshot.vram_baseline_mb,
                snapshot.vram_peak_mb,
            )
            collector.set_ram(
                snapshot.ram_baseline_mb,
                snapshot.ram_peak_mb,
            )
            self.last_metrics = collector.finish()
