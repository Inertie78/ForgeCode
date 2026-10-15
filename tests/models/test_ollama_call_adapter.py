# tests/models/test_ollama_call_adapter.py

import pytest
from forgecode.models.backends.ollama.call_adapter import OllamaCallAdapter


class DummyClient:
    def chat(self, **k): return {"message": {"content": "ok"}}


@pytest.mark.asyncio
async def test_call_adapter():
    c = DummyClient()
    a = OllamaCallAdapter()
    out = await a.run_chat(c, {})
    assert out["message"]["content"] == "ok"
