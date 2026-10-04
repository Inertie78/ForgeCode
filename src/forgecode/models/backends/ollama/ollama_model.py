# models/backends/ollama/ollama_model.py

# pylint: disable=no-member

from __future__ import annotations

from typing import Any, AsyncIterator, Optional

from forgecode.models.core.metrics import CallMetrics, MetricsCollector
from forgecode.models.core.vram_sampler import VramSampler

import asyncio
import httpx
import ollama

from forgecode.core.config import RUNTIME_SETTINGS
from forgecode.core.logger import LoggerManager

from forgecode.models.core.base import (
    BaseLLM,
    CompletionRequest,
    CompletionResponse,
    EmbeddingsRequest,
    EmbeddingsResponse,
)

from .payload_builder import OllamaPayloadBuilder
from .response_parser import OllamaResponseParser
from .text_extractor import extract_text_from_response
from .text_cleaner import clean_text
from .call_adapter import OllamaCallAdapter, _extract_tokens

# ---------------------------------------------------------------------------
# FALLBACKS
# ---------------------------------------------------------------------------
# Ces valeurs ne sont utilisées QUE si config/settings.json
# ne contient pas la section ollama.timeouts.*.
# La source de vérité reste settings.json.
# ---------------------------------------------------------------------------

FALLBACK_CONNECT_S = 5.0
FALLBACK_READ_S = 300.0
FALLBACK_WRITE_S = 60.0
FALLBACK_POOL_S = 5.0
FALLBACK_ADAPTER_MARGIN_S = 30.0


def _load_ollama_timeouts() -> dict[str, float]:
    """
    Lit les timeouts Ollama depuis RUNTIME_SETTINGS.

    Retourne un dict avec les clés :
        connect_s, read_s, write_s, pool_s, adapter_margin_s
    """
    ollama_cfg = RUNTIME_SETTINGS.get("ollama", {})
    if not isinstance(ollama_cfg, dict):
        ollama_cfg = {}

    timeouts = ollama_cfg.get("timeouts", {})
    if not isinstance(timeouts, dict):
        timeouts = {}

    return {
        "connect_s": float(timeouts.get("connect_s", FALLBACK_CONNECT_S)),
        "read_s": float(timeouts.get("read_s", FALLBACK_READ_S)),
        "write_s": float(timeouts.get("write_s", FALLBACK_WRITE_S)),
        "pool_s": float(timeouts.get("pool_s", FALLBACK_POOL_S)),
        "adapter_margin_s": float(
            timeouts.get("adapter_margin_s", FALLBACK_ADAPTER_MARGIN_S)
        ),
    }


class OllamaLLM(BaseLLM):
    """
    Wrapper Ollama.

    Le client httpx sous-jacent est configuré avec des timeouts
    explicites pour éviter tout blocage infini si Ollama ne répond pas
    (OOM, deadlock GPU, plusieurs modèles chargés en concurrence).

    Les timeouts sont lus depuis config/settings.json
    (section ollama.timeouts), avec des fallbacks sûrs dans le code.
    """

    def __init__(self, config: Any) -> None:
        super().__init__(config)

        api_url = getattr(config, "api_url", None)

        # ------------------------------------------------------------------
        # Timeouts : settings.json → fallback code
        # ------------------------------------------------------------------
        t = _load_ollama_timeouts()

        http_timeout = httpx.Timeout(
            connect=t["connect_s"],
            read=t["read_s"],
            write=t["write_s"],
            pool=t["pool_s"],
        )

        # ------------------------------------------------------------------
        # Client Ollama avec timeout explicite
        # ------------------------------------------------------------------
        # Note : ollama-python accepte un httpx.Timeout.
        # C'est ce timeout qui LIBÈRE réellement le thread bloqué
        # dans httpx.read().
        # ------------------------------------------------------------------
        if api_url:
            self.client = ollama.Client(
                host=api_url,
                timeout=http_timeout,
            )
        else:
            self.client = ollama.Client(timeout=http_timeout)

        # ------------------------------------------------------------------
        # Adapter asyncio (ceinture de sécurité côté event loop)
        # ------------------------------------------------------------------
        adapter_timeout = t["read_s"] + t["adapter_margin_s"]

        self.payloads = OllamaPayloadBuilder()
        self.calls = OllamaCallAdapter(timeout=adapter_timeout)
        self.parser = OllamaResponseParser()
        self.logger = LoggerManager.get_logger(self.__class__.__name__)

        self.logger.info(
            "🔧 [OllamaLLM] Client initialisé "
            "(connect=%.1fs read=%.1fs write=%.1fs pool=%.1fs, "
            "adapter=%.1fs)",
            t["connect_s"],
            t["read_s"],
            t["write_s"],
            t["pool_s"],
            adapter_timeout,
        )

    # ---------------------------------------------------------
    # METRICS
    # ---------------------------------------------------------

    def _record_metrics_from_calls(self) -> None:
        """
        Récupère les métriques du dernier appel Ollama
        (stockées dans self.calls.last_metrics) et les publie
        dans self._metrics via BaseLLM.set_metrics().

        No-op si last_metrics est None (embeddings, erreur, etc.).
        """
        metrics: Optional[CallMetrics] = getattr(
            self.calls, "last_metrics", None
        )
        if metrics is not None:
            self.set_metrics(metrics)

    # ---------------------------------------------------------
    # COMPLETION
    # ---------------------------------------------------------

    async def complete(
        self,
        request: CompletionRequest,
    ) -> CompletionResponse:

        payload = self.payloads.build_chat_payload(request, stream=False)

        try:
            res = await self.calls.run_chat(self.client, payload)
            text = extract_text_from_response(res)

            if text:
                self.logger.debug(
                    f"🔧 [OllamaLLM] Extracted text: {text[:200]}..."
                )
            else:
                self.logger.warning(
                    "⚠️ [OllamaLLM] No text extracted from response"
                )

            tool_calls = self.parser.parse_tool_calls(res)

            self.parser.update_stats(
                self._stats,
                res,
                getattr(request.config, "context_length", 0),
            )

            # -----------------------------
            # Métriques (latence, tokens, VRAM, RAM)
            # -----------------------------
            self._record_metrics_from_calls()

            return CompletionResponse(
                text=text,
                tool_calls=tool_calls,
                raw=res,
            )

        except Exception as e:
            self.logger.error(f"🚨 [OllamaLLM] Error in complete: {e}")
            return CompletionResponse(
                text="",
                tool_calls=[],
                raw={"error": str(e)},
            )

    # ---------------------------------------------------------
    # STREAMING
    # ---------------------------------------------------------

    def stream_completion(
        self,
        request: CompletionRequest,
    ) -> AsyncIterator[str]:
        """
        Stream la réponse Ollama token par token.

        Retourne directement un ``AsyncIterator[str]`` (contrat
        ``BaseLLM``) tout en conservant le pont
        thread → asyncio via une queue interne.

        Un ``async def _impl()`` interne porte la logique
        asynchrone (générateur), et la méthode publique reste
        synchrone pour satisfaire le contrat de ``BaseLLM``
        (pyright + pylint).
        """

        async def _impl() -> AsyncIterator[str]:
            payload = self.payloads.build_chat_payload(
                request, stream=True
            )

            loop = asyncio.get_running_loop()
            queue: asyncio.Queue[tuple[str, Any]] = asyncio.Queue()

            def _producer() -> None:
                last_chunk = None
                try:
                    for chunk in self.client.chat(**payload):
                        if not isinstance(chunk, dict):
                            continue
                        last_chunk = chunk

                        message = chunk.get("message")
                        if not isinstance(message, dict):
                            continue
                        content = message.get("content")
                        if not isinstance(content, str):
                            continue

                        content = clean_text(content)
                        if not content:
                            continue

                        loop.call_soon_threadsafe(
                            queue.put_nowait, ("token", content)
                        )

                except Exception as exc:
                    loop.call_soon_threadsafe(
                        queue.put_nowait, ("error", exc)
                    )
                finally:
                    loop.call_soon_threadsafe(
                        queue.put_nowait, ("done", last_chunk)
                    )

            # ---------------------------------------------------------
            # MÉTRIQUES : démarrage du collector + sampler
            # ---------------------------------------------------------
            collector = MetricsCollector()
            sampler = VramSampler()
            collector.start()
            sampler.start()

            producer_task = loop.run_in_executor(None, _producer)
            final_chunk = None
            first_token = True

            try:
                while True:
                    event_type, value = await queue.get()

                    if event_type == "token":
                        if first_token:
                            collector.mark_first_token()
                            first_token = False
                        yield value
                        continue
                    if event_type == "error":
                        raise value
                    if event_type == "done":
                        final_chunk = value
                        break
            finally:
                await producer_task

                # ---------------------------------------------------------
                # MÉTRIQUES : arrêt sampler + injection dans le collector
                # ---------------------------------------------------------
                snapshot = sampler.stop()
                collector.set_vram(
                    snapshot.vram_baseline_mb,
                    snapshot.vram_peak_mb,
                )
                collector.set_ram(
                    snapshot.ram_baseline_mb,
                    snapshot.ram_peak_mb,
                )

            # Stats tokens (mise à jour du _stats comme avant)
            if final_chunk is not None:
                self.parser.update_stats(
                    self._stats,
                    final_chunk,
                    getattr(request.config, "context_length", 0),
                )

                # Tokens : ChatResponse → attributs, dict → clés
                prompt_tokens, completion_tokens = _extract_tokens(
                    final_chunk
                )
                collector.record_prompt_tokens(prompt_tokens)
                collector.record_completion_tokens(completion_tokens)

            # ---------------------------------------------------------
            # MÉTRIQUES : publication
            # ---------------------------------------------------------
            self.set_metrics(collector.finish())

        return _impl()

    # ---------------------------------------------------------
    # EMBEDDINGS
    # ---------------------------------------------------------

    async def embed(
        self,
        request: EmbeddingsRequest,
    ) -> EmbeddingsResponse:

        vectors = []

        for text in request.texts:
            payload = self.payloads.build_embedding_payload(request, text)
            res = await self.calls.run_embedding(self.client, payload)

            if not isinstance(res, dict):
                raise RuntimeError("Invalid Ollama embedding response.")

            embedding = res.get("embedding")
            if not isinstance(embedding, list):
                raise RuntimeError(
                    "Ollama embedding response "
                    "does not contain a valid 'embedding' list."
                )

            vectors.append(embedding)

        return EmbeddingsResponse(embeddings=vectors, raw=None)
