# src/forgecode/benchmarks/agentic/spec.py

"""
Spécifications déclaratives des LLMs à benchmarker.

Une LLMSpec décrit *quoi* exécuter (modèle, backend, device, options).
Le harness ne connaît ni les backends, ni les modèles, ni le matériel :
il itère sur des specs et délègue à build_llm() / unload_llm().

Responsabilités :
    - définir LLMSpec (dataclass frozen, sérialisable)
    - charger une liste de specs depuis un fichier JSON
    - construire un BaseLLM à partir d'une spec (build_llm)
    - libérer les ressources d'un LLM (unload_llm)

Ne fait pas :
    - exécuter le benchmark (voir harness.py)
    - choisir les specs à exécuter (rôle de run.py)
    - connaître les tâches (voir tasks/*.json)

Design :
    - device est *déclaratif* (label), pas prescriptif : chaque backend
      l'interprète comme il peut (Ollama l'ignore, llama.cpp le traduit
      en n_gpu_layers).
    - aucune liste DEFAULT_SPECS en dur : les specs viennent de specs.json
    - spec_id stable = identité de la config dans les rapports
    - canonical_id = identité sémantique du modèle (modèle + quant),
      indépendante du backend et du device. Sert à la jointure avec
      le benchmark simple (ranking cross-benchmark).
    - unload_llm best-effort : ne lève jamais, libère VRAM si possible
"""

from __future__ import annotations

import gc
import json
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any, Optional

from forgecode.models.core import BaseLLM, LLMConfig


# ---------------------------------------------------------------------------
# CONSTANTES
# ---------------------------------------------------------------------------

VALID_BACKENDS = ("ollama", "llama_cpp")
VALID_DEVICES = ("cpu", "gpu", "auto")

DEFAULT_SPECS_PATH = Path(__file__).parent / "specs.json"


# ---------------------------------------------------------------------------
# SPÉCIFICATION
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class LLMSpec:
    """
    Spécification déclarative d'un LLM à benchmarker.

    Toute la connaissance matérielle est portée par la spec. Le harness
    ne fait que l'exécuter.

    Le champ canonical_id est l'identité sémantique du modèle
    (modèle + quantization), partagée entre backends. Il permet la
    jointure avec les cellules du benchmark simple.
    """

    spec_id: str
    canonical_id: str
    backend: str
    model_id: str

    # Modèle (llama_cpp uniquement)
    model_path: str = ""

    # Matériel (déclaratif)
    device: str = "auto"

    # llama.cpp spécifique
    n_gpu_layers: int = 0
    n_threads: int = 0
    n_ctx: int = 4096
    n_batch: int = 512

    # Génération
    temperature: float = 0.0
    max_tokens: int = 1024

    # Extras backend (kwargs passés à LLMConfig.extra)
    extra: dict[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if not self.spec_id:
            raise ValueError("spec_id required")
        if not self.canonical_id:
            raise ValueError(
                f"canonical_id required for spec '{self.spec_id}'. "
                f"Example: 'llama3.1-8b-q4km' (sans suffixe backend)."
            )
        if self.backend not in VALID_BACKENDS:
            raise ValueError(
                f"Unknown backend '{self.backend}' for spec '{self.spec_id}'. "
                f"Valid: {VALID_BACKENDS}"
            )
        if self.device not in VALID_DEVICES:
            raise ValueError(
                f"Unknown device '{self.device}' for spec '{self.spec_id}'. "
                f"Valid: {VALID_DEVICES}"
            )
        if self.backend == "llama_cpp" and not self.model_path:
            raise ValueError(
                f"Spec '{self.spec_id}' has backend=llama_cpp but no model_path."
            )

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "LLMSpec":
        return cls(**data)


# ---------------------------------------------------------------------------
# CHARGEMENT
# ---------------------------------------------------------------------------


def load_specs(path: Optional[Path] = None) -> list[LLMSpec]:
    """
    Charge les specs depuis un fichier JSON.

    Format attendu :
        {"specs": [ {spec_id, canonical_id, backend, model_id, ...}, ... ]}

    Args:
        path : chemin du fichier (défaut : benchmarks/agentic/specs.json)

    Returns:
        Liste de LLMSpec.

    Raises:
        FileNotFoundError : si le fichier n'existe pas.
        ValueError        : si le format est invalide.
    """
    specs_path = path or DEFAULT_SPECS_PATH
    if not specs_path.exists():
        raise FileNotFoundError(f"Specs file not found: {specs_path}")

    raw = json.loads(specs_path.read_text(encoding="utf-8"))
    if not isinstance(raw, dict) or "specs" not in raw:
        raise ValueError(
            f"Invalid specs file format: expected {{'specs': [...]}}, "
            f"got {type(raw).__name__}"
        )

    specs_raw = raw["specs"]
    if not isinstance(specs_raw, list):
        raise ValueError("'specs' must be a list")

    return [LLMSpec.from_dict(item) for item in specs_raw]


def find_spec(specs: list[LLMSpec], spec_id: str) -> LLMSpec:
    """Trouve une spec par son id. Lève ValueError si absente."""
    for spec in specs:
        if spec.spec_id == spec_id:
            return spec
    available = ", ".join(s.spec_id for s in specs)
    raise ValueError(f"Spec '{spec_id}' not found. Available: {available}")


# ---------------------------------------------------------------------------
# CONSTRUCTION
# ---------------------------------------------------------------------------


def _resolve_gpu_layers(spec: LLMSpec) -> int:
    """
    Traduit spec.device en n_gpu_layers pour llama.cpp.

    - spec.n_gpu_layers explicite (non-zéro) → priorité absolue
    - device="cpu"  → 0
    - device="gpu"  → -1
    - device="auto" → -1 (raisonnable pour une RTX 3060 12 GB)
    """
    if spec.n_gpu_layers != 0:
        return spec.n_gpu_layers
    if spec.device == "cpu":
        return 0
    return -1


def _build_ollama(spec: LLMSpec) -> BaseLLM:
    """
    Construit un OllamaLLM.

    Note : Ollama gère le device en interne. spec.device est ignoré
    (déclaratif uniquement).
    """
    from forgecode.models.backends.ollama.ollama_model import OllamaLLM

    config = LLMConfig(
        model_name=spec.model_id,
        temperature=spec.temperature,
        max_tokens=spec.max_tokens,
        api_url=spec.extra.get("api_url", "http://localhost:11434"),
    )
    return OllamaLLM(config)


def _build_llama_cpp(spec: LLMSpec) -> BaseLLM:
    """Construit un LlamaCppLLM en respectant device → n_gpu_layers."""
    from forgecode.models.backends.llama_cpp.llama_cpp_model import LlamaCppLLM

    config = LLMConfig(
        model_name=spec.model_id,
        temperature=spec.temperature,
        max_tokens=spec.max_tokens,
        n_threads=spec.n_threads or 12,
        n_batch=spec.n_batch,
        n_gpu_layers=_resolve_gpu_layers(spec),
        extra={
            "model_path": spec.model_path,
            "n_ctx": spec.n_ctx,
            **spec.extra,
        },
    )
    return LlamaCppLLM(config)


def build_llm(spec: LLMSpec) -> BaseLLM:
    """
    Construit un BaseLLM à partir d'une spec.

    Le harness ne connaît aucun backend : il appelle build_llm() et
    utilise le retour. Ajouter un backend = ajouter une branche ici.
    """
    if spec.backend == "ollama":
        return _build_ollama(spec)
    if spec.backend == "llama_cpp":
        return _build_llama_cpp(spec)
    # __post_init__ garantit qu'on n'arrive jamais ici
    raise ValueError(f"Unsupported backend: {spec.backend}")


# ---------------------------------------------------------------------------
# LIBÉRATION
# ---------------------------------------------------------------------------


def _unload_ollama(llm: BaseLLM) -> None:
    """
    Demande à Ollama de décharger le modèle de la VRAM.

    Best-effort : utilise httpx si dispo, sinon urllib.
    """
    api_url = getattr(llm.config, "api_url", None) or "http://localhost:11434"
    model_name = llm.config.model_name
    payload = {"model": model_name, "keep_alive": 0}

    try:
        import httpx  # type: ignore[import-not-found]

        httpx.post(f"{api_url}/api/generate", json=payload, timeout=10.0)
        return
    except ImportError:
        pass
    except Exception:  # noqa: BLE001
        return

    try:
        import urllib.request

        data = json.dumps(payload).encode("utf-8")
        req = urllib.request.Request(
            f"{api_url}/api/generate",
            data=data,
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=10.0):  # noqa: S310
            pass
    except Exception:  # noqa: BLE001
        pass


def _unload_llama_cpp(llm: BaseLLM) -> None:
    """
    Libère la VRAM/RAM d'un modèle llama.cpp.

    - appelle close() si dispo
    - del + gc.collect()
    - vide le cache CUDA si torch est là
    """
    close = getattr(llm, "close", None)
    if callable(close):
        try:
            close()
        except Exception:  # noqa: BLE001
            pass

    del llm
    gc.collect()

    try:
        import torch  # type: ignore[import-not-found]

        if torch.cuda.is_available():
            torch.cuda.empty_cache()
    except ImportError:
        pass
    except Exception:  # noqa: BLE001
        pass


def unload_llm(llm: BaseLLM) -> None:
    """
    Libère les ressources d'un LLM avant de charger le suivant.

    Best-effort : ne lève jamais. Dispatch selon le module du backend.
    """
    module = type(llm).__module__
    try:
        if "ollama" in module:
            _unload_ollama(llm)
        elif "llama_cpp" in module:
            _unload_llama_cpp(llm)
    except Exception:  # noqa: BLE001
        pass


__all__ = [
    "LLMSpec",
    "load_specs",
    "find_spec",
    "build_llm",
    "unload_llm",
    "VALID_BACKENDS",
    "VALID_DEVICES",
    "DEFAULT_SPECS_PATH",
]
