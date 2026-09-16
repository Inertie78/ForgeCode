# tests/test_llama_prompt_builder.py

from models.backends.llama_cpp.prompt_builder import LlamaPromptBuilder
from models.core.base import CompletionRequest, LLMConfig


def test_prompt_builder():
    cfg = LLMConfig(model_name="m")
    req = CompletionRequest(config=cfg, messages=[{"role": "user", "content": "hi"}])
    b = LlamaPromptBuilder()

    p = b.build(req)

    # Le builder utilise ChatML → on vérifie ce format
    assert "<|im_start|>user" in p
    assert "hi" in p
