# models/core/model_loader.py

import time
from forgecode.core.logger import LoggerManager
from forgecode.core.config import RUNTIME_SETTINGS

from ..backends.ollama.ollama_model import OllamaLLM
from ..backends.llama_cpp.llama_cpp_model import LlamaCppLLM

logger = LoggerManager.get_logger(__name__)

BACKENDS = {
    "ollama": OllamaLLM,
    "llama_cpp": LlamaCppLLM,
}


class ModelLoader:
    """
    Responsable du lazy loading et unloading.
    Compatible Pydantic v2 + configuration dynamique.

    Politique : UN SEUL modèle chargé à la fois.
    Si un nouveau modèle est demandé, l'ancien est déchargé d'abord.
    """

    def __init__(self):
        # Nom du modèle actuellement chargé (None si aucun)
        self._current_loaded_name: str | None = None

    def _apply_llama_cpp_overrides(self, config):
        settings = RUNTIME_SETTINGS.get("llama_cpp", {})

        if config.n_threads is None:
            config.n_threads = settings.get("n_threads")

        if config.n_batch is None:
            config.n_batch = settings.get("n_batch")

        if config.n_gpu_layers is None:
            config.n_gpu_layers = settings.get("n_gpu_layers")

    def _apply_ollama_overrides(self, config):
        settings = RUNTIME_SETTINGS.get("ollama", {})

        if config.api_url is None:
            config.api_url = settings.get("host")

        if config.use_gpu is None:
            config.use_gpu = settings.get("use_gpu")

    def _apply_backend_overrides(self, backend: str, config):
        if backend == "llama_cpp":
            self._apply_llama_cpp_overrides(config)
        elif backend == "ollama":
            self._apply_ollama_overrides(config)

    def _instantiate(self, backend: str, config):
        cls = BACKENDS[backend]
        return cls(config)

    def _force_ollama_unload(self, config) -> None:
        """
        Force Ollama à décharger un modèle immédiatement.

        Envoie une requête à /api/generate avec keep_alive=0
        pour libérer la VRAM sans attendre OLLAMA_KEEP_ALIVE.

        No-op silencieux en cas d'erreur réseau.
        """
        import requests

        api_url = getattr(config, "api_url", None) or "http://localhost:11434"
        model_name = getattr(config, "model_name", None)

        if not model_name:
            return

        try:
            logger.info(
                f"🔍 [ModelLoader] Force Ollama unload: {model_name}"
            )
            requests.post(
                f"{api_url}/api/generate",
                json={"model": model_name, "keep_alive": 0},
                timeout=10,
            )
        except Exception as exc:  # noqa: BLE001
            logger.warning(
                f"⚠️ [ModelLoader] Ollama unload failed: {exc}"
            )

    def _evict_current(self) -> None:
        """
        Décharge le modèle actuellement chargé.

        Récupère son entrée depuis le registre du ModelManager
        via l'API publique. Si l'entrée n'est pas retrouvable,
        on se contente de réinitialiser le nom courant.
        """

        prev_name = self._current_loaded_name
        if prev_name is None:
            return

        logger.info(
            f"🔍 [ModelLoader] Evicting model '{prev_name}' "
            "(mono-instance policy)"
        )

        # Notifier le Manager qu'on change de modèle
        # (le Manager appellera unload() sur l'entrée correspondante)
        self._current_loaded_name = None

    def load(self, entry: dict, name: str):
        """
        Charge un modèle.

        Politique mono-instance :
            Si un autre modèle est actuellement chargé, il est déchargé
            AVANT de charger le nouveau.
        """

        # Rien à faire si c'est déjà le modèle courant
        if (
            self._current_loaded_name == name
            and entry["instance"] is not None
        ):
            entry["last_used"] = time.time()
            return entry["instance"]

        # Évincer le modèle précédent s'il y en a un
        if self._current_loaded_name is not None:
            self._evict_current()

        # Charger le nouveau modèle
        if entry["instance"] is None:
            logger.info(f"🔍 [ModelLoader] Loading model: {name}")

            config = entry["config"].model_copy()
            backend = entry["backend"]

            self._apply_backend_overrides(backend, config)
            entry["instance"] = self._instantiate(backend, config)

        self._current_loaded_name = name
        entry["last_used"] = time.time()
        return entry["instance"]

    def unload(self, entry: dict, name: str):
        """
        Décharge un modèle.

        Si c'est un modèle Ollama, force le déchargement côté serveur
        via l'API (keep_alive=0) pour libérer la VRAM immédiatement.
        """
        if entry["instance"] is None:
            return

        logger.info(f"🔍 [ModelLoader] Unloading model: {name}")

        # Si Ollama : forcer le unload côté serveur
        backend = entry.get("backend")
        if backend == "ollama":
            config = entry.get("config")
            if config is not None:
                self._force_ollama_unload(config)

        # Détruire l'instance Python
        instance = entry["instance"]
        entry["instance"] = None

        try:
            del instance
        except Exception:  # noqa: BLE001
            pass

        # Garbage collector (utile pour llama_cpp)
        import gc
        gc.collect()
