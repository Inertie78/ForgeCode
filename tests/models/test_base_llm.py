# tests/models/test_base_llm.py
import asyncio
import pytest
from typing import AsyncIterator

from forgecode.models.core.base import BaseLLM, LLMConfig, CompletionRequest, CompletionResponse, EmbeddingsRequest, EmbeddingsResponse


class DummyLLM(BaseLLM):
    async def complete(self, request: CompletionRequest) -> CompletionResponse:
        return CompletionResponse(text="hello world", tool_calls=[], raw=None)

    async def stream_completion(self, request: CompletionRequest) -> AsyncIterator[str]:
        for ch in "hello":
            yield ch

    async def embed(self, request: EmbeddingsRequest) -> EmbeddingsResponse:
        return EmbeddingsResponse(embeddings=[[0.1, 0.2, 0.3] for _ in request.texts])


@pytest.mark.asyncio
async def test_dummy():
    cfg = LLMConfig(model_name="dummy")
    llm = DummyLLM(cfg)

    req = CompletionRequest(
        system_prompt=None,
        messages=[{"role": "user", "content": "test"}],
        tools=None,
        tool_choice=None,
        config=cfg,
    )

    res = await llm.complete(req)
    assert res.text == "hello world"

    chunks = []
    async for c in llm.stream_completion(req):
        chunks.append(c)
    assert "".join(chunks) == "hello"

    emb_req = EmbeddingsRequest(texts=["a", "b"], config=cfg)
    emb_res = await llm.embed(emb_req)
    assert len(emb_res.embeddings) == 2
