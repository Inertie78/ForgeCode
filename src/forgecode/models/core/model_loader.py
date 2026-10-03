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
    """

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

    def load(self, entry: dict, name: str):
        if entry["instance"] is None:
            logger.info(f"🔍 [ModelLoader] Loading model: {name}")

            config = entry["config"].model_copy()
            backend = entry["backend"]

            self._apply_backend_overrides(backend, config)
            entry["instance"] = self._instantiate(backend, config)

        entry["last_used"] = time.time()
        return entry["instance"]

    def unload(self, entry: dict, name: str):
        if entry["instance"] is not None:
            logger.info(f"🔍 [ModelLoader] Unloading model: {name}")
            entry["instance"] = None
