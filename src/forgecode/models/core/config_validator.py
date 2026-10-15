# models/core/config_validator.py

from __future__ import annotations

import json
from pathlib import Path

# Backends autorisés (Transformers + vLLM supprimés)
VALID_BACKENDS = {"ollama", "llama_cpp"}

# Tiers autorisés
VALID_TIERS = {"core", "heavy", "ephemeral"}

# Rôles autorisés
ALLOWED_ROLES = {
    "general",
    "reasoning",
    "coding",
    "disabled",
    "reasoning_light",
}

# Champs obligatoires
REQUIRED_FIELDS = {
    "name",
    "backend",
    "model_name",
    "role",
    "temperature",
    "max_tokens",
    "extra",
}


class ConfigError(Exception):
    pass


def validate_model_entry(entry: dict):
    # Champs obligatoires
    missing = REQUIRED_FIELDS - entry.keys()
    if missing:
        raise ConfigError(
            f"Champs manquants dans le modèle "
            f"{entry.get('name')}: {missing}"
        )

    # Backend valide
    if entry["backend"] not in VALID_BACKENDS:
        raise ConfigError(f"Backend invalide: {entry['backend']}")

    # Tier
    tier = entry.get("tier", "core")
    if tier not in VALID_TIERS:
        raise ConfigError(
            f"Tier invalide pour {entry['name']}: {tier}"
        )

    # Role
    role = entry.get("role", "general")
    if role not in ALLOWED_ROLES:
        raise ConfigError(
            f"Role invalide pour {entry['name']}: {role}"
        )

    # Extra doit être un dict
    if not isinstance(entry["extra"], dict):
        raise ConfigError(
            f"extra doit être un dict pour {entry['name']}"
        )

    # Vérification GGUF (llama_cpp)
    if entry["backend"] == "llama_cpp":
        model_path = entry["extra"].get("model_path")
        if not model_path:
            raise ConfigError(
                f"llama_cpp nécessite model_path pour "
                f"{entry['name']}"
            )

    # Vérification Ollama
    if entry["backend"] == "ollama":
        # Rien à valider pour l’instant
        pass


def validate_config(path: str | Path):
    path = Path(path)
    data = json.loads(
        path.read_text(encoding="utf-8")
    )

    if "models" not in data:
        raise ConfigError(
            "Le fichier JSON doit contenir une clé 'models'"
        )

    if not isinstance(data["models"], list):
        raise ConfigError("'models' doit être une liste")

    for entry in data["models"]:
        validate_model_entry(entry)

    return True
