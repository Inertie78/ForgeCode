# models/core/model_factory.py

from __future__ import annotations

from typing import Any

from .base import LLMConfig
from .model_manager import ModelManager


def build_models(data: dict[str, Any]) -> ModelManager:
    """
    Construit un ModelManager à partir d'une configuration déjà parsée.

    Responsabilités :
    - construire les LLMConfig ;
    - enregistrer les modèles dans le ModelManager.

    Ne fait pas :
    - lecture du disque ;
    - sélection du modèle courant ;
    - configuration des fallbacks.
    """

    if not isinstance(data, dict):
        raise TypeError(
            f"Expected configuration dict, got {type(data).__name__}"
        )

    models = data.get("models")

    if not isinstance(models, list):
        raise ValueError(
            "Invalid model configuration: 'models' must be a list."
        )

    manager = ModelManager()

    for index, model_data in enumerate(models):
        if not isinstance(model_data, dict):
            raise ValueError(
                f"Invalid model entry at index {index}: "
                f"expected object, got {type(model_data).__name__}"
            )

        try:
            name = model_data["name"]
            backend = model_data["backend"]
            model_name = model_data["model_name"]
        except KeyError as exc:
            raise ValueError(
                f"Missing required model field: {exc.args[0]}"
            ) from exc

        # model_factory.py
        extra = model_data.get("extra", {})
        if not isinstance(extra, dict):
            extra = {}

        config = LLMConfig(
            model_name=model_name,
            temperature=model_data.get("temperature", 0.2),
            max_tokens=model_data.get("max_tokens", 512),
            # D34.3-07 : fenêtre de contexte (Ollama options.num_ctx).
            # Priorité au JSON (models.json), sinon défaut via
            # ModelLoader._apply_ollama_overrides (settings.json).
            num_ctx=model_data.get("num_ctx"),
            # Champs llama.cpp : priorité à extra (models.json),
            # fallback settings.json appliqué plus tard par ModelLoader.
            n_threads=extra.get("n_threads"),
            n_batch=extra.get("n_batch"),
            n_gpu_layers=extra.get("n_gpu_layers"),
            # Format de réponse (JSON mode Ollama)
            response_format=extra.get("response_format"),
            extra=extra,
        )

        manager.register(
            name=name,
            backend=backend,
            config=config,
            tier=model_data.get("tier", "core"),
            role=model_data.get("role", "general"),
            extra=model_data.get("extra"),
        )

    return manager
