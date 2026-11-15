# tests/models/test_ollama_model.py

import pytest

pytest.importorskip("ollama")


# Empêche ce fichier de tourner en parallèle avec test_llama_cpp_model.py.
pytestmark = pytest.mark.xdist_group("ollama_serial")
from forgecode.models.backends.ollama.ollama_model import OllamaLLM
from forgecode.models.core.base import LLMConfig, CompletionRequest


class DummyClient:
    def chat(self, **k):
        return {"message": {"content": "hi"}, "prompt_eval_count": 1, "eval_count": 1}


@pytest.mark.asyncio
async def test_ollama_model(monkeypatch):
    monkeypatch.setattr("ollama.Client", lambda *a, **k: DummyClient())

    # Correction : utiliser model_name, car c’est ce que ton LLMConfig exige
    m = OllamaLLM(LLMConfig(model_name="m"))

    req = CompletionRequest(config=m.config, messages=[{"role": "user", "content": "x"}])

    res = await m.complete(req)
    assert res.text == "hi"
