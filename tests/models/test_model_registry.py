# tests/models/test_model_registry.py

from forgecode.models.core.model_registry import ModelRegistry
from forgecode.models.core.base import LLMConfig


def test_registry_register_and_get():
    r = ModelRegistry()
    cfg = LLMConfig(model_name="m")

    r.register("m1", "llama_cpp", cfg, "core", "general")

    assert "m1" in r.list()
    assert r.get_entry("m1")["backend"] == "llama_cpp"
