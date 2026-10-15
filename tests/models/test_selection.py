# tests/models/test_selection.py

from forgecode.models.core.model_manager import ModelManager
from forgecode.models.selection import select_default_model
from forgecode.models.core.base import LLMConfig


def _cfg():
    return LLMConfig(model_name="x")


def test_select_llama_cpp_first():
    mm = ModelManager()
    mm.register("a", "llama_cpp", _cfg(), tier="core", role="general")
    mm.register("b", "ollama", _cfg(), tier="core", role="general")

    select_default_model(mm)
    assert mm.get_current() == "a"


def test_select_ollama_if_no_llama():
    mm = ModelManager()
    mm.register("b", "ollama", _cfg(), tier="core", role="general")

    select_default_model(mm)
    assert mm.get_current() == "b"


def test_select_first_if_no_priority():
    mm = ModelManager()
    mm.register("x", "other", _cfg(), tier="core", role="general")
    mm.register("y", "other", _cfg(), tier="core", role="general")

    select_default_model(mm)
    assert mm.get_current() == "x"
