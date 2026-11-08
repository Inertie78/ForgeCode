# tests/models/test_model_loader.py

from forgecode.models.core.model_loader import ModelLoader
from forgecode.models.core.base import LLMConfig


class DummyModel:
    def __init__(self, cfg):
        pass


def test_model_loader(monkeypatch):
    """Vérifie que ``ModelLoader`` utilise ``_get_backend_class``.

    Depuis le refactor (lazy import des backends), ``BACKENDS`` n'est
    plus un dict module-level. On patche ``_get_backend_class`` pour
    injecter un backend factice.
    """
    from forgecode.models.core import model_loader as mod

    def fake_get_backend_class(backend: str):
        if backend == "dummy":
            return DummyModel
        raise ValueError(f"Unknown backend: {backend}")

    monkeypatch.setattr(
        mod,
        "_get_backend_class",
        fake_get_backend_class,
    )

    entry = {
        "backend": "dummy",
        "config": LLMConfig(model_name="dummy"),
        "instance": None,
    }
    loader = ModelLoader()

    inst = loader.load(entry, "x")
    assert isinstance(inst, DummyModel)
