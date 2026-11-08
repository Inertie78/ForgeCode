# models/backends/ollama/ollama_model.py

# pylint: disable=no-member

from __future__ import annotations

from typing import Any, AsyncIterator, Optional

from forgecode.models.core.metrics import CallMetrics, MetricsCollector
from forgecode.models.core.vram_sampler import VramSampler

import asyncio
import httpx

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

FALLBACK_CONNECT_S = 5.0
FALLBACK_READ_S = 300.0
FALLBACK_WRITE_S = 60.0
FALLBACK_POOL_S = 5.0
FALLBACK_ADAPTER_MARGIN_S = 30.0


def _load_ollama_timeouts() -> dict[str, float]:
    """Lit les timeouts Ollama depuis RUNTIME_SETTINGS."""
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


def _import_ollama() -> Any:
    """Lazy import of the ollama SDK.

    Raises:
        ImportError: if the ``ollama`` package is not installed.
            Message actionnable (pip install).
    """
    try:
        import ollama  # noqa: PLC0415
    except ImportError as exc:
        raise ImportError(
            "ollama is not installed. "
            "Install with: pip install -e '.[ollama]' "
            "or: pip install ollama>=0.3"
        ) from exc
    return ollama


class OllamaLLM(BaseLLM):
    """
    Wrapper Ollama.

    Le client httpx sous-jacent est configuré avec des timeouts
    explicites pour éviter tout blocage infini si Ollama ne répond pas
    (OOM, deadlock GPU, plusieurs modèles chargés en concurrence).

    L'import du SDK ``ollama`` est **lazy** : il n'a lieu qu'à la
    construction d'``OllamaLLM``, pas au chargement du module. Cela
    permet d'importer ``forgecode.models.backends.ollama.ollama_model``
    sans avoir ``ollama`` installé (utile pour les tests et la CI).
    """

    def __init__(self, config: Any) -> None:
        super().__init__(config)

        api_url = getattr(config, "api_url", None)

        t = _load_ollama_timeouts()

        http_timeout = httpx.Timeout(
            connect=t["connect_s"],
            read=t["read_s"],
            write=t["write_s"],
            pool=t["pool_s"],
        )

        # Lazy import : n'échoue que si on instancie OllamaLLM.
        ollama = _import_ollama()

        if api_url:
            self.client = ollama.Client(
                host=api_url,
                timeout=http_timeout,
            )
        else:
            self.client = ollama.Client(timeout=http_timeout)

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

                snapshot = sampler.stop()
                collector.set_vram(
                    snapshot.vram_baseline_mb,
                    snapshot.vram_peak_mb,
                )
                collector.set_ram(
                    snapshot.ram_baseline_mb,
                    snapshot.ram_peak_mb,
                )

            if final_chunk is not None:
                self.parser.update_stats(
                    self._stats,
                    final_chunk,
                    getattr(request.config, "context_length", 0),
                )

                prompt_tokens, completion_tokens = _extract_tokens(
                    final_chunk
                )
                collector.record_prompt_tokens(prompt_tokens)
                collector.record_completion_tokens(completion_tokens)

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
