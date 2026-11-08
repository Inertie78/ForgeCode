# tests/models/test_llama_cpp_model.py
"""Tests for LlamaCppLLM with lazy llama_cpp import."""

from __future__ import annotations

from typing import Any, Iterator
from unittest.mock import MagicMock

import pytest

from forgecode.models.core.base import (
    CompletionRequest,
    EmbeddingsRequest,
    LLMConfig,
)


# Isole ce fichier dans son propre worker xdist : le mock de
# `_import_llama_cpp` doit être posé avant l'import du module,
# et un autre test peut l'avoir déjà importé.
pytestmark = pytest.mark.xdist_group("llama_cpp_model_isolated")


class FakeLlama:
    """Minimal stand-in for ``llama_cpp.Llama``."""

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        self._closed = False

    def create_chat_completion(
        self, *, stream: bool = False, **kwargs: Any
    ) -> Any:
        if stream:
            return self._iter_stream()
        return {
            "choices": [
                {
                    "message": {
                        "role": "assistant",
                        "content": "hello from fake llama",
                    }
                }
            ],
            "usage": {
                "prompt_tokens": 5,
                "completion_tokens": 3,
                "total_tokens": 8,
            },
        }

    def _iter_stream(self) -> Iterator[dict[str, Any]]:
        yield {"choices": [{"delta": {"content": "hello"}}]}
        yield {"choices": [{"delta": {"content": " from"}}]}
        yield {"choices": [{"delta": {"content": " fake"}}]}

    def embed(self, text: str) -> list[float]:
        return [0.1, 0.2, 0.3]

    def close(self) -> None:
        self._closed = True


def _make_fake_llama_cpp_module() -> MagicMock:
    fake = MagicMock()
    fake.Llama = FakeLlama
    fake.llama_types = MagicMock()
    return fake


@pytest.fixture
def fake_llama_cpp(monkeypatch: pytest.MonkeyPatch) -> MagicMock:
    """Patch ``_import_llama_cpp`` in the llama_cpp_model module."""
    fake = _make_fake_llama_cpp_module()

    def fake_import():
        return fake.Llama, fake.llama_types

    from forgecode.models.backends.llama_cpp import (
        llama_cpp_model as mod,
    )
    monkeypatch.setattr(mod, "_import_llama_cpp", fake_import)
    return fake


# ---------------------------------------------------------------------------
# Tests
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_llama_cpp_model_complete(
    fake_llama_cpp: MagicMock,
    tmp_path,
) -> None:
    model_path = tmp_path / "fake.gguf"
    model_path.write_text("fake", encoding="utf-8")

    from forgecode.models.backends.llama_cpp.llama_cpp_model import (
        LlamaCppLLM,
    )

    config = LLMConfig(
        model_name="fake",
        extra={"model_path": str(model_path)},
    )
    llm = LlamaCppLLM(config)

    req = CompletionRequest(
        config=config,
        messages=[{"role": "user", "content": "hi"}],
    )
    res = await llm.complete(req)
    assert "hello from fake llama" in res.text


@pytest.mark.asyncio
async def test_llama_cpp_model_stream(
    fake_llama_cpp: MagicMock,
    tmp_path,
) -> None:
    model_path = tmp_path / "fake.gguf"
    model_path.write_text("fake", encoding="utf-8")

    from forgecode.models.backends.llama_cpp.llama_cpp_model import (
        LlamaCppLLM,
    )

    config = LLMConfig(
        model_name="fake",
        extra={"model_path": str(model_path)},
    )
    llm = LlamaCppLLM(config)

    req = CompletionRequest(
        config=config,
        messages=[{"role": "user", "content": "hi"}],
    )
    tokens: list[str] = []
    async for token in llm.stream_completion(req):
        tokens.append(token)
    assert "".join(tokens) == "hello from fake"


@pytest.mark.asyncio
async def test_llama_cpp_model_embed(
    fake_llama_cpp: MagicMock,
    tmp_path,
) -> None:
    model_path = tmp_path / "fake.gguf"
    model_path.write_text("fake", encoding="utf-8")

    from forgecode.models.backends.llama_cpp.llama_cpp_model import (
        LlamaCppLLM,
    )

    config = LLMConfig(
        model_name="fake",
        extra={"model_path": str(model_path)},
    )
    llm = LlamaCppLLM(config)

    req = EmbeddingsRequest(config=config, texts=["hello", "world"])
    res = await llm.embed(req)
    assert len(res.embeddings) == 2
    assert res.embeddings[0] == [0.1, 0.2, 0.3]
