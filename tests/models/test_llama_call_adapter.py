# tests/models/test_llama_call_adapter.py

import pytest
from forgecode.models.backends.llama_cpp.call_adapter import LlamaCppCaller


@pytest.mark.asyncio
async def test_llama_call_adapter():
    c = LlamaCppCaller()
    out = await c.run(lambda: 42)
    assert out == 42
