# models/backends/llama_cpp/llama_cpp_model.py

# pylint: disable=no-name-in-module,import-error

from __future__ import annotations

from dataclasses import replace
from typing import Any, AsyncIterator, Optional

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


def _import_llama_cpp() -> tuple[Any, Any]:
    """Lazy import of the llama_cpp SDK.

    Returns:
        (Llama, llama_types): the Llama class and its types module.

    Raises:
        ImportError: if the ``llama-cpp-python`` package is not
            installed. Message actionnable (pip install).
    """
    try:
        from llama_cpp import Llama  # noqa: PLC0415
        from llama_cpp import llama_types  # noqa: PLC0415
    except ImportError as exc:
        raise ImportError(
            "llama-cpp-python is not installed. "
            "Install with: pip install -e '.[llama-cpp]' "
            "or: pip install llama-cpp-python>=0.2"
        ) from exc
    return Llama, llama_types


class LlamaCppLLM(BaseLLM):
    """
    Wrapper llama.cpp refactorisé.

    L'import de ``llama_cpp`` est **lazy** : il n'a lieu qu'à la
    construction d'``LlamaCppLLM``, pas au chargement du module.
    Cela permet d'importer
    ``forgecode.models.backends.llama_cpp.llama_cpp_model`` sans avoir
    ``llama-cpp-python`` installé.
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

        n_ctx = int(config.extra.get("n_ctx", 32768))
        n_ctx = max(n_ctx, 4096)

        # ``Llama`` est une classe (PascalCase), pas une variable.
        # pylint: disable=invalid-name
        Llama, _ = _import_llama_cpp()
        # pylint: enable=invalid-name

        self._llm = Llama(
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
        if self._closed:
            return
        self._closed = True
        try:
            self._llm.close()
        except Exception as exc:  # noqa: BLE001
            self.logger.warning(
                f"⚠️ [LlamaCppLLM] close() failed: {exc}"
            )

    # ---------------------------------------------------------
    # HELPERS
    # ---------------------------------------------------------

    @staticmethod
    def _build_messages(
        request: CompletionRequest,
    ) -> list[dict[str, Any]]:
        """Construit la liste des messages au format attendu.

        On retourne ``list[dict[str, Any]]`` (pas le TypedDict
        llama-cpp) car on n'a pas importé llama_types ici. Le cast
        se fait au point d'appel si nécessaire.
        """
        valid_roles = {"system", "user", "assistant"}

        messages: list[dict[str, Any]] = []

        if request.system_prompt:
            messages.append(
                {
                    "role": "system",
                    "content": request.system_prompt,
                }
            )

        for msg in request.messages:
            role = (msg.get("role") or "user").lower()
            if role not in valid_roles:
                role = "user"
            messages.append(
                {
                    "role": role,
                    "content": msg.get("content", ""),
                }
            )

        return messages

    # ---------------------------------------------------------
    # METRICS
    # ---------------------------------------------------------

    def _record_metrics_from_calls(self) -> None:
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

        def _call() -> dict[str, Any]:
            return self._llm.create_chat_completion(
                messages=messages,
                max_tokens=cfg.max_tokens,
                temperature=cfg.temperature,
                top_p=cfg.top_p,
            )

        res = await self.calls.run(_call)
        text = self.parser.parse_text(res)

        self.parser.update_stats(self._stats, res, cfg.max_tokens)
        self._record_metrics_from_calls()

        return CompletionResponse(text=text, tool_calls=[], raw=res)

    # ---------------------------------------------------------
    # STREAMING
    # ---------------------------------------------------------

    def stream_completion(
        self, request: CompletionRequest
    ) -> AsyncIterator[str]:
        async def _impl() -> AsyncIterator[str]:
            cfg = request.config
            messages = self._build_messages(request)

            final_chunk: Optional[dict[str, Any]] = None

            def _iter() -> Any:
                nonlocal final_chunk
                stream = self._llm.create_chat_completion(
                    messages=messages,
                    max_tokens=cfg.max_tokens,
                    temperature=cfg.temperature,
                    top_p=cfg.top_p,
                    stream=True,
                )
                for chunk in stream:
                    final_chunk = chunk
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
