# tests/test_llama_cpp_model.py

import pytest
from models.backends.llama_cpp.llama_cpp_model import LlamaCppLLM
from models.core.base import LLMConfig, CompletionRequest


class DummyLlama:
    def __call__(self, *a, **k):
        return {"choices": [{"text": "ok"}]}
    def embed(self, t): return [1,2,3]
    def n_ctx(self): return 4096


@pytest.mark.asyncio
async def test_llama_cpp_model(monkeypatch):
    monkeypatch.setattr(
        "models.backends.llama_cpp.llama_cpp_model.Llama",
        lambda *a, **k: DummyLlama()
    )

    # Correction : utiliser extra={"model_path": "..."} car c’est ce que ton code supporte
    cfg = LLMConfig(model_name="m", extra={"model_path": "x"})
    m = LlamaCppLLM(cfg)

    req = CompletionRequest(config=m.config, messages=[{"role": "user", "content": "x"}])

    res = await m.complete(req)
    assert res.text == "ok"
