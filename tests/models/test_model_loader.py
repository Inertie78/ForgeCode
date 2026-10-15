# tests/models/test_model_loader.py

from forgecode.models.core.model_loader import ModelLoader
from forgecode.models.core.base import LLMConfig


class DummyModel:
    def __init__(self, cfg):
        pass


def test_model_loader(monkeypatch):
    monkeypatch.setattr(
        "forgecode.models.core.model_loader.BACKENDS",
        {"dummy": DummyModel}
    )

    entry = {"backend": "dummy", "config": LLMConfig(model_name="dummy"), "instance": None}
    loader = ModelLoader()

    inst = loader.load(entry, "x")
    assert isinstance(inst, DummyModel)
