# tests/models/test_llama_cpp_model.py

import pytest

from forgecode.models.backends.llama_cpp.llama_cpp_model import LlamaCppLLM
from forgecode.models.core.base import LLMConfig, CompletionRequest


class DummyLlama:
    """
    Mock minimal de Llama pour tester LlamaCppLLM sans charger un GGUF.

    Doit exposer :
        - n_ctx : attribut
        - create_chat_completion(...) : méthode utilisée par complete() et stream_completion()
        - embed(text) : méthode utilisée par embed()
    """

    def __init__(self) -> None:
        self.n_ctx = 4096

    def create_chat_completion(
        self,
        messages,
        max_tokens=None,
        temperature=None,
        top_p=None,
        stream=False,
        **kwargs,
    ):
        if stream:
            # Simule un stream de 2 chunks puis un chunk final avec usage
            return iter([
                {
                    "choices": [
                        {"delta": {"content": "hello"}}
                    ],
                    "usage": None,
                },
                {
                    "choices": [
                        {"delta": {"content": " world"}}
                    ],
                    "usage": None,
                },
                {
                    "choices": [
                        {"delta": {}}
                    ],
                    "usage": {
                        "prompt_tokens": 5,
                        "completion_tokens": 2,
                        "total_tokens": 7,
                    },
                },
            ])

        return {
            "choices": [
                {
                    "index": 0,
                    "message": {
                        "role": "assistant",
                        "content": "hello world",
                    },
                    "finish_reason": "stop",
                }
            ],
            "usage": {
                "prompt_tokens": 5,
                "completion_tokens": 2,
                "total_tokens": 7,
            },
        }

    def embed(self, text):
        return [0.1, 0.2, 0.3]


@pytest.mark.asyncio
async def test_llama_cpp_model_complete(monkeypatch):
    """Vérifie que complete() appelle create_chat_completion et parse le texte."""
    monkeypatch.setattr(
        "forgecode.models.backends.llama_cpp.llama_cpp_model.Llama",
        lambda *a, **k: DummyLlama(),
    )

    cfg = LLMConfig(model_name="m", extra={"model_path": "x"})
    m = LlamaCppLLM(cfg)

    req = CompletionRequest(
        config=m.config,
        messages=[{"role": "user", "content": "x"}],
    )

    res = await m.complete(req)
    assert res.text == "hello world"

    # Vérifie que les stats ont été mises à jour
    stats = m.get_stats()
    assert stats["prompt_tokens"] == 5
    assert stats["completion_tokens"] == 2
    assert stats["total_tokens"] == 7


@pytest.mark.asyncio
async def test_llama_cpp_model_stream(monkeypatch):
    """Vérifie que stream_completion() yield les tokens du stream."""
    monkeypatch.setattr(
        "forgecode.models.backends.llama_cpp.llama_cpp_model.Llama",
        lambda *a, **k: DummyLlama(),
    )

    cfg = LLMConfig(model_name="m", extra={"model_path": "x"})
    m = LlamaCppLLM(cfg)

    req = CompletionRequest(
        config=m.config,
        messages=[{"role": "user", "content": "x"}],
    )

    chunks = []
    async for c in m.stream_completion(req):
        chunks.append(c)

    assert "".join(chunks) == "hello world"


@pytest.mark.asyncio
async def test_llama_cpp_model_embed(monkeypatch):
    """Vérifie que embed() retourne les vecteurs du mock."""
    monkeypatch.setattr(
        "forgecode.models.backends.llama_cpp.llama_cpp_model.Llama",
        lambda *a, **k: DummyLlama(),
    )

    cfg = LLMConfig(model_name="m", extra={"model_path": "x"})
    m = LlamaCppLLM(cfg)

    from forgecode.models.core.base import EmbeddingsRequest

    req = EmbeddingsRequest(texts=["a", "b"], config=m.config)
    res = await m.embed(req)

    assert len(res.embeddings) == 2
    assert res.embeddings[0] == [0.1, 0.2, 0.3]
