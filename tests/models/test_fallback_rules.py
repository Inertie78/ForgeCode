# tests/models/test_fallback_rules.py
from forgecode.models.core.model_manager import ModelManager
from forgecode.models.fallback.fallback_rules import apply_fallbacks
from forgecode.models.core.base import LLMConfig


def _mk_cfg():
    return LLMConfig(model_name="x")


def test_fallback_general_to_general():
    mm = ModelManager()
    mm.register("a", "backend", _mk_cfg(), tier="core", role="general")
    mm.register("b", "backend", _mk_cfg(), tier="core", role="general")

    apply_fallbacks(mm)

    entry = mm.registry.get_entry("a")
    assert entry["fallback"] in ("b",)


def test_fallback_reasoning_to_light():
    mm = ModelManager()
    mm.register("r", "backend", _mk_cfg(), tier="core", role="reasoning")
    mm.register("l", "backend", _mk_cfg(), tier="core", role="reasoning_light")

    apply_fallbacks(mm)

    entry = mm.registry.get_entry("r")
    assert entry["fallback"] == "l"


def test_fallback_heavy_to_core():
    mm = ModelManager()
    mm.register("h", "backend", _mk_cfg(), tier="heavy", role="general")
    mm.register("c", "backend", _mk_cfg(), tier="core", role="general")

    apply_fallbacks(mm)

    entry = mm.registry.get_entry("h")
    assert entry["fallback"] == "c"
