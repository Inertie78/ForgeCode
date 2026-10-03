# benchmarks/agentic/orch_spec.py

"""
Spécification d'une configuration d'orchestrateur (mode orch).

En mode orch, on ne teste pas un LLMSpec (1 LLM) mais une configuration
complète de l'orchestrateur (plusieurs LLMs par rôle, via models.json).

OrchSpec référence :
    - un fichier de config (config/models.json par défaut)
    - un label lisible (pour les rapports)

Design :
    - spec_id dérivé du nom de fichier (orch::models.json)
    - compatible avec le reste du harness (comme LLMSpec)
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any


# ---------------------------------------------------------------------------
# CONSTANTES
# ---------------------------------------------------------------------------

DEFAULT_MODELS_CONFIG = Path("config/models.json")
ORCH_SPEC_PREFIX = "orch"
ORCH_BACKEND = "orch"
ORCH_DEVICE = "multi"   # l'orchestrateur utilise plusieurs LLMs


# ---------------------------------------------------------------------------
# ORCH SPEC
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class OrchSpec:
    """
    Spécification d'une configuration d'orchestrateur.

    Contrairement à LLMSpec (1 modèle), OrchSpec référence un fichier
    models.json qui définit plusieurs LLMs par rôle.
    """

    spec_id: str
    models_config_path: Path
    label: str = ""

    def __post_init__(self) -> None:
        if not self.spec_id:
            raise ValueError("spec_id est requis")
        if not self.models_config_path:
            raise ValueError("models_config_path est requis")
        # Path("") est Path(".") → on rejette aussi
        if str(self.models_config_path) in ("", "."):
            raise ValueError("models_config_path est requis")
        # Conversion Path si str
        if isinstance(self.models_config_path, str):
            object.__setattr__(
                self, "models_config_path",
                Path(self.models_config_path),
            )

    @property
    def backend(self) -> str:
        """Backend fictif pour cohérence avec LLMSpec."""
        return ORCH_BACKEND

    @property
    def device(self) -> str:
        """Device fictif pour cohérence avec LLMSpec."""
        return ORCH_DEVICE

    def to_dict(self) -> dict[str, Any]:
        return {
            "spec_id": self.spec_id,
            "models_config_path": str(self.models_config_path),
            "label": self.label,
            "backend": self.backend,
            "device": self.device,
        }

    @classmethod
    def from_path(
        cls,
        path: Path,
        label: str = "",
    ) -> "OrchSpec":
        """
        Construit un OrchSpec depuis un chemin de fichier.

        Le spec_id est dérivé du nom de fichier :
            config/models.json → orch::models.json
        """
        path = Path(path)
        spec_id = f"{ORCH_SPEC_PREFIX}::{path.name}"
        return cls(
            spec_id=spec_id,
            models_config_path=path,
            label=label or f"forgecode.{path.name}",
        )


# ---------------------------------------------------------------------------
# CHARGEMENT
# ---------------------------------------------------------------------------


def load_orch_specs(
    paths: list[Path] | None = None,
) -> list[OrchSpec]:
    """
    Charge une liste d'OrchSpec.

    Args:
        paths : liste de chemins vers des models.json
                (None → [DEFAULT_MODELS_CONFIG])

    Returns:
        Liste d'OrchSpec.
    """
    if paths is None:
        paths = [DEFAULT_MODELS_CONFIG]

    specs: list[OrchSpec] = []
    for path in paths:
        if not path.exists():
            raise FileNotFoundError(
                f"Fichier de config introuvable : {path}"
            )
        specs.append(OrchSpec.from_path(path))
    return specs


def find_orch_spec(
    specs: list[OrchSpec],
    spec_id: str,
) -> OrchSpec:
    """Trouve un OrchSpec par son id. Lève ValueError si absent."""
    for spec in specs:
        if spec.spec_id == spec_id:
            return spec
    available = ", ".join(s.spec_id for s in specs)
    raise ValueError(
        f"OrchSpec '{spec_id}' not found. Available: {available}"
    )


__all__ = [
    "OrchSpec",
    "load_orch_specs",
    "find_orch_spec",
    "DEFAULT_MODELS_CONFIG",
    "ORCH_SPEC_PREFIX",
    "ORCH_BACKEND",
    "ORCH_DEVICE",
]
