# models/backends/llama_cpp/llama_cpp_model.py

# pylint: disable=no-name-in-module,import-error

from __future__ import annotations

from dataclasses import replace
from typing import Any, AsyncIterator, Optional, cast

from llama_cpp import Llama
from llama_cpp.llama_types import (
    ChatCompletionRequestMessage,
    CreateChatCompletionResponse,
    CreateChatCompletionStreamResponse,
)

from forgecode.models.core.base import (
    BaseLLM,
    CompletionRequest,
    CompletionResponse,
    EmbeddingsRequest,
    EmbeddingsResponse,
)
from forgecode.models.core.metrics import CallMetrics

from .call_adapter import LlamaCppCaller
from .response_parser import LlamaCppParser

from forgecode.core.logger import LoggerManager


class LlamaCppLLM(BaseLLM):
    """
    Wrapper llama.cpp refactorisé :
    - call_adapter : exécution dans un thread + métriques
    - response_parser : extraction du texte et des stats

    Le prompt est construit par `create_chat_completion()` qui
    applique automatiquement le chat template du GGUF.
    """

    def __init__(self, config):
        super().__init__(config)

        model_path = config.extra.get("model_path")

        if not isinstance(model_path, str) or not model_path:
            raise ValueError(
                "Invalid or missing model_path in "
                "LLMConfig.extra['model_path'] "
                "(expected a non-empty string)"
            )

        n_threads = (
            config.n_threads
            if config.n_threads is not None
            else 8
        )

        n_gpu_layers = (
            config.n_gpu_layers
            if config.n_gpu_layers is not None
            else -1
        )

        # Contexte configurable par modèle
        n_ctx = int(config.extra.get("n_ctx", 32768))

        n_ctx = max(n_ctx, 4096)

        self._llm: Llama = Llama(
            model_path=model_path,
            n_ctx=n_ctx,
            n_threads=n_threads,
            n_gpu_layers=n_gpu_layers,
            rope_freq_base=1e6,
            flash_attn=True,
            use_mmap=True,
            use_mlock=False,
            verbose=False,
        )
        self._closed: bool = False

        self.calls = LlamaCppCaller()
        self.parser = LlamaCppParser()

        self.logger = LoggerManager.get_logger(__name__)

    # ---------------------------------------------------------
    # LIFECYCLE
    # ---------------------------------------------------------

    def close(self) -> None:
        """
        Libère explicitement la VRAM (llama_free côté C).

        llama-cpp-python n'appelle pas llama_free() de manière
        déterministe via __del__/gc.collect(). Sans close() explicite,
        la VRAM reste allouée côté C et le chargement suivant échoue
        (OOM).

        Idempotent : peut être appelé plusieurs fois sans erreur.
        """
        if self._closed:
            return
        self._closed = True
        try:
            self._llm.close()
        except Exception as exc:  # noqa: BLE001
            self.logger.warning(f"⚠️ [LlamaCppLLM] close() failed: {exc}")

    # ---------------------------------------------------------
    # HELPERS
    # ---------------------------------------------------------

    @staticmethod
    def _build_messages(
        request: CompletionRequest,
    ) -> list[ChatCompletionRequestMessage]:
        """
        Construit la liste des messages au format attendu par
        `create_chat_completion()`.

        Le system prompt est ajouté en premier si présent.
        Les rôles invalides sont normalisés en "user".

        Note : on construit des dicts Python et on les `cast` en
        `ChatCompletionRequestMessage` car le type llama-cpp-python
        est une union de TypedDicts à `role` littéral, incompatible
        avec `dict[str, str]` générique.
        """
        valid_roles = {"system", "user", "assistant"}

        messages: list[ChatCompletionRequestMessage] = []

        if request.system_prompt:
            messages.append(
                cast(
                    ChatCompletionRequestMessage,
                    {
                        "role": "system",
                        "content": request.system_prompt,
                    },
                )
            )

        for msg in request.messages:
            role = (msg.get("role") or "user").lower()
            if role not in valid_roles:
                role = "user"
            messages.append(
                cast(
                    ChatCompletionRequestMessage,
                    {
                        "role": role,
                        "content": msg.get("content", ""),
                    },
                )
            )

        return messages

    # ---------------------------------------------------------
    # METRICS
    # ---------------------------------------------------------

    def _record_metrics_from_calls(self) -> None:
        """
        Récupère les métriques du dernier appel llama.cpp
        (latence + VRAM + RAM, dans self.calls.last_metrics),
        les enrichit avec les tokens issus de self._stats,
        puis publie le résultat via BaseLLM.set_metrics().

        No-op si last_metrics est None.
        """
        base: Optional[CallMetrics] = getattr(
            self.calls, "last_metrics", None
        )
        if base is None:
            return

        prompt_tokens = int(self._stats.get("prompt_tokens", 0) or 0)
        completion_tokens = int(
            self._stats.get("completion_tokens", 0) or 0
        )
        total_tokens = prompt_tokens + completion_tokens

        latency_s = base.latency_s
        tokens_per_s = (
            completion_tokens / latency_s if latency_s > 0 else 0.0
        )

        enriched = replace(
            base,
            prompt_tokens=prompt_tokens,
            completion_tokens=completion_tokens,
            total_tokens=total_tokens,
            tokens_per_s=round(tokens_per_s, 3),
        )

        self.set_metrics(enriched)

    # ---------------------------------------------------------
    # COMPLETION
    # ---------------------------------------------------------

    async def complete(
        self, request: CompletionRequest
    ) -> CompletionResponse:
        cfg = request.config
        messages = self._build_messages(request)

        def _call() -> CreateChatCompletionResponse:
            return cast(
                CreateChatCompletionResponse,
                self._llm.create_chat_completion(
                    messages=messages,
                    max_tokens=cfg.max_tokens,
                    temperature=cfg.temperature,
                    top_p=cfg.top_p,
                ),
            )

        res = await self.calls.run(_call)
        text = self.parser.parse_text(res)

        self.parser.update_stats(self._stats, res, cfg.max_tokens)

        # -----------------------------
        # Métriques (latence, tokens, VRAM, RAM)
        # -----------------------------
        self._record_metrics_from_calls()

        return CompletionResponse(text=text, tool_calls=[], raw=res)

    # ---------------------------------------------------------
    # STREAMING
    # ---------------------------------------------------------

    def stream_completion(
        self, request: CompletionRequest
    ) -> AsyncIterator[str]:
        """
        Stream la réponse llama.cpp token par token.

        Retourne directement un ``AsyncIterator[str]`` (contrat
        ``BaseLLM``) tout en déléguant l'exécution bloquante à
        ``self.calls.run_stream``.

        Un ``async def _impl()`` interne porte la logique
        asynchrone (générateur), et la méthode publique reste
        synchrone pour satisfaire le contrat de ``BaseLLM``
        (pyright + pylint).
        """

        async def _impl() -> AsyncIterator[str]:
            cfg = request.config
            messages = self._build_messages(request)

            final_chunk: Optional[
                CreateChatCompletionStreamResponse
            ] = None

            def _iter() -> Any:
                nonlocal final_chunk
                stream = cast(
                    Any,
                    self._llm.create_chat_completion(
                        messages=messages,
                        max_tokens=cfg.max_tokens,
                        temperature=cfg.temperature,
                        top_p=cfg.top_p,
                        stream=True,
                    ),
                )
                for chunk in stream:
                    final_chunk = cast(
                        CreateChatCompletionStreamResponse, chunk
                    )
                    token = self.parser.parse_stream_token(chunk)
                    if token:
                        yield token

            chunks = self.calls.run_stream(_iter)

            async for c in chunks:
                if c:
                    yield c

            if final_chunk is not None:
                self.parser.update_stats(
                    self._stats, final_chunk, cfg.max_tokens
                )
            else:
                self.parser.update_stats(
                    self._stats, {}, cfg.max_tokens
                )

            # -----------------------------
            # Métriques (latence, TTFT, tokens, VRAM, RAM)
            # -----------------------------
            self._record_metrics_from_calls()

        return _impl()

    # ---------------------------------------------------------
    # EMBEDDINGS
    # ---------------------------------------------------------

    async def embed(
        self, request: EmbeddingsRequest
    ) -> EmbeddingsResponse:
        vectors = []

        def _embed_one(text: str):
            return self._llm.embed(text)

        for txt in request.texts:
            emb = await self.calls.run(_embed_one, txt)
            vectors.append(emb)

        return EmbeddingsResponse(embeddings=vectors, raw=None)
