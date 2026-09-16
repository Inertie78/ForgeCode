# models/llama_cpp_model.py

from __future__ import annotations
from typing import AsyncIterator

from llama_cpp import Llama

from models.core.base import (
    BaseLLM,
    CompletionRequest,
    CompletionResponse,
    EmbeddingsRequest,
    EmbeddingsResponse,
)

from .prompt_builder import LlamaPromptBuilder
from .call_adapter import LlamaCppCaller
from .response_parser import LlamaCppParser


class LlamaCppLLM(BaseLLM):
    """
    Wrapper llama.cpp refactorisé :
    - prompt_builder
    - call_adapter
    - response_parser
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

        if n_ctx < 4096:
            n_ctx = 4096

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

        self.prompts = LlamaPromptBuilder()
        self.calls = LlamaCppCaller()
        self.parser = LlamaCppParser()


    # ---------------------------------------------------------
    # COMPLETION
    # ---------------------------------------------------------
    async def complete(self, request: CompletionRequest) -> CompletionResponse:
        prompt = self.prompts.build(request)

        def _call():
            cfg = request.config
            return self._llm(
                prompt,
                max_tokens=cfg.max_tokens,
                temperature=cfg.temperature,
                top_p=cfg.top_p,
                stop=cfg.stop if isinstance(cfg.stop, list) else [cfg.stop] if cfg.stop else None,
                repeat_penalty=1.1,
            )


        res = await self.calls.run(_call)
        text = self.parser.parse_text(res)

        self.parser.update_stats(self._stats, self._llm, request.config.max_tokens)

        return CompletionResponse(text=text, tool_calls=[], raw=res)

    # ---------------------------------------------------------
    # STREAMING
    # ---------------------------------------------------------
    async def stream_completion(self, request: CompletionRequest) -> AsyncIterator[str]:
        prompt = self.prompts.build(request)

        def _iter():
            cfg = request.config
            for chunk in self._llm(
                prompt,
                max_tokens=cfg.max_tokens,
                temperature=cfg.temperature,
                top_p=cfg.top_p,
                stop=cfg.stop if isinstance(cfg.stop, list) else [cfg.stop] if cfg.stop else None,
                stream=True,
                repeat_penalty=1.1,
            ):
                yield self.parser.parse_stream_token(chunk)


        chunks = self.calls.run_stream(_iter)

        async for c in chunks:
            if c:
                yield c

        self.parser.update_stats(self._stats, self._llm, request.config.max_tokens)

    # ---------------------------------------------------------
    # EMBEDDINGS
    # ---------------------------------------------------------
    async def embed(self, request: EmbeddingsRequest) -> EmbeddingsResponse:
        vectors = []

        def _embed_one(text: str):
            return self._llm.embed(text)

        for txt in request.texts:
            emb = await self.calls.run(_embed_one, txt)
            vectors.append(emb)

        return EmbeddingsResponse(embeddings=vectors, raw=None)
