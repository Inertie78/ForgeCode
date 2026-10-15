# models/selection/selection.py

from __future__ import annotations

from ..core.model_manager import ModelManager


def _first_by_backend(mm: ModelManager, backend: str) -> str | None:
    for name in mm.list_models():
        entry = mm.registry.get_entry(name)
        if entry["backend"] == backend:
            return name
    return None


def select_default_model(mm: ModelManager) -> None:
    """
    Sélectionne le modèle courant selon une stratégie simple mais extensible.

    Priorité :
    1) backend == "llama_cpp"
    2) backend == "ollama"
    3) premier modèle
    """
    models = mm.list_models()
    if not models:
        return

    # 1) Priorité : modèles llama_cpp (GGUF)
    llama = _first_by_backend(mm, "llama_cpp")
    if llama:
        mm.set_current(llama)
        return

    # 2) Sinon : modèles Ollama
    ollama = _first_by_backend(mm, "ollama")
    if ollama:
        mm.set_current(ollama)
        return

    # 3) Sinon : premier modèle
    mm.set_current(models[0])
