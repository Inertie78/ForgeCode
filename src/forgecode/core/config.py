# core/config.py

from __future__ import annotations

import json
import logging
import warnings
from functools import lru_cache
from pathlib import Path
from typing import Any, Literal

from pydantic import Field, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

from .constants import (
    DEFAULT_ENV_FILE,
    ENVIRONMENT as _RESOLVED_ENVIRONMENT,
    PROJECT_ROOT,
)

# Logger de configuration (visible au boot)
_config_logger = logging.getLogger("forgecode.config")


class Settings(BaseSettings):
    """
    Central runtime configuration for ForgeCode.

    Loaded from environment variables and optional .env file.
    Supports multiple runtime profiles (dev, debug, prod, test).
    """

    # ------------------------------------------------------------------
    # Pydantic v2 configuration
    # ------------------------------------------------------------------

    model_config = SettingsConfigDict(
        env_file=DEFAULT_ENV_FILE,
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",  # tolère les variables d'env inconnues
    )

    # ------------------------------------------------------------------
    # Core
    # ------------------------------------------------------------------

    app_name: str = Field(
        default="ForgeCode",
        description="Application name",
    )

    environment: Literal["dev", "debug", "prod", "test"] = Field(
        default=_RESOLVED_ENVIRONMENT,
        validation_alias="FORGECODE_ENVIRONMENT",
        description="Runtime environment profile",
    )

    debug: bool = Field(
        default=False,
        validation_alias="FORGECODE_DEBUG",  # ← n'accepte QUE ce nom
        description=(
            "Active le mode debug applicatif "
            "(PlannerAgent, CodingAgent, etc.)"
        ),
    )

    # ------------------------------------------------------------------
    # Paths
    # ------------------------------------------------------------------

    project_root: Path = Field(
        default=PROJECT_ROOT,
        description="Root of the ForgeCode project",
    )

    logs_dir: Path = Field(
        default=PROJECT_ROOT / "logs",
        description="Directory for log files",
    )

    workspace_dir: Path = Field(
        default=PROJECT_ROOT / "workspace",
        description="Workspace root",
    )

    # ------------------------------------------------------------------
    # LLM / models
    # ------------------------------------------------------------------

    default_model: str = Field(
        default="deepseek-coder",
        description="Default LLM model name",
    )

    model_provider: Literal[
        "ollama",
        "transformers",
        "llama_cpp",
        "vllm",
    ] = Field(
        default="ollama",
        description="Default LLM backend provider",
    )

    # ------------------------------------------------------------------
    # Runtime limits
    # ------------------------------------------------------------------

    max_tokens: int = Field(
        default=4096,
        description="Maximum tokens per completion",
    )

    context_window: int = Field(
        default=16384,
        description="Global context window size",
    )

    max_concurrent_tasks: int = Field(
        default=4,
        description="Max concurrent async tasks",
    )

    # ------------------------------------------------------------------
    # Logging
    # ------------------------------------------------------------------

    log_level: str = Field(
        default="INFO",
        description="Global log level",
    )

    log_json: bool = Field(
        default=False,
        description="Enable JSON logging",
    )

    log_rotation: str = Field(
        default="10 MB",
        description="Log file rotation size",
    )

    # ------------------------------------------------------------------
    # Security
    # ------------------------------------------------------------------

    sandbox_enabled: bool = Field(
        default=True,
        description="Enable sandbox protections",
    )

    allow_shell_commands: bool = Field(
        default=True,
        description="Allow shell tool execution",
    )

    strict_mode: bool = Field(
        default=False,
        description="Stricter safety checks",
    )

    # ------------------------------------------------------------------
    # Validators
    # ------------------------------------------------------------------

    @field_validator("log_level")
    @classmethod
    def _validate_log_level(cls, value: str) -> str:
        """Normalise et valide le niveau de log."""
        valid_levels = {"DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"}
        normalized = value.upper().strip()

        if normalized not in valid_levels:
            warnings.warn(
                f"Unknown LOG_LEVEL='{value}'. "
                f"Valid: {sorted(valid_levels)}. "
                f"Falling back to 'INFO'.",
                stacklevel=2,
            )
            return "INFO"

        return normalized

    @field_validator("debug", mode="before")
    @classmethod
    def _set_debug_from_env(
        cls,
        value: Any,
        info: Any,
    ) -> bool:
        """
        Détermine le mode debug.

        Priorité :
            1. FORGECODE_DEBUG explicite (env var ou .env)
            2. environment == "dev" (auto)
        """
        # Cas 1 : valeur explicite fournie via FORGECODE_DEBUG
        if value is not None:
            # Conversion robuste : accepte "true", "1", "yes", True...
            if isinstance(value, bool):
                return value
            if isinstance(value, str):
                return value.strip().lower() in {"true", "1", "yes", "on"}
            return bool(value)

        # Cas 2 : déduire de l'environnement
        environment = info.data.get("environment", "dev")
        return environment == "dev"

    @field_validator(
        "logs_dir",
        "workspace_dir",
        mode="before",
    )
    @classmethod
    def _ensure_paths(
        cls,
        value: Any,
        info: Any,
    ) -> Path:
        """Convertit en Path absolu et crée le dossier si besoin."""
        root_value = info.data.get("project_root", PROJECT_ROOT)
        root = root_value if isinstance(root_value, Path) else Path(root_value)
        path = value if isinstance(value, Path) else Path(value)

        if not path.is_absolute():
            path = root / path

        path.mkdir(parents=True, exist_ok=True)
        return path

    @model_validator(mode="after")
    def _validate_log_consistency(self) -> "Settings":
        """
        Garantit la cohérence entre `debug`, `environment`
        et `log_level`.

        Règles :
            - prod + DEBUG → interdit (raise)
            - test + DEBUG → avertissement
            - debug=True + log_level=INFO → info silencieuse
        """
        if self.environment == "prod" and self.log_level == "DEBUG":
            raise ValueError(
                "LOG_LEVEL=DEBUG is forbidden in production. "
                "Use INFO or higher."
            )

        if self.environment == "test" and self.log_level == "DEBUG":
            warnings.warn(
                "LOG_LEVEL=DEBUG in test environment generates massive logs. "
                "Consider LOG_LEVEL=INFO for tests.",
                stacklevel=2,
            )

        return self

    @model_validator(mode="after")
    def _log_effective_config(self) -> "Settings":
        """
        Log la configuration effective au démarrage.

        Niveau adapté à l'environnement :
        - dev/debug → INFO (visible)
        - test/prod → WARNING (visible sans bruit)
        """
        level = (
            logging.WARNING
            if self.environment in ("test", "prod")
            else logging.INFO
        )
        _config_logger.log(
            level,
            "🔧 [Config] environment=%s | debug=%s | log_level=%s | env_file=%s",
            self.environment,
            self.debug,
            self.log_level,
            _describe_env_file_source(),
        )
        return self

# ----------------------------------------------------------------------
# ENV FILE DESCRIPTION
# ----------------------------------------------------------------------


def _describe_env_file_source() -> str:
    """Retourne une description lisible du .env chargé."""
    if DEFAULT_ENV_FILE is None:
        return "(no .env file — Pydantic defaults)"

    try:
        relative = DEFAULT_ENV_FILE.relative_to(PROJECT_ROOT)
        return str(relative)
    except ValueError:
        return str(DEFAULT_ENV_FILE)


# ----------------------------------------------------------------------
# SETTINGS SINGLETON
# ----------------------------------------------------------------------


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """
    Retourne une instance singleton de Settings.

    La config est loggée une seule fois au premier appel.
    """
    return Settings()


# ----------------------------------------------------------------------
# RUNTIME SETTINGS
# ----------------------------------------------------------------------


def load_runtime_settings() -> dict[str, Any]:
    """
    Charge les réglages runtime depuis config/settings.json.

    Complète Pydantic Settings qui gère les variables d'env
    et le fichier .env.
    """
    settings_path = PROJECT_ROOT / "config" / "settings.json"

    if not settings_path.exists():
        return {}

    try:
        with settings_path.open("r", encoding="utf-8") as file:
            data = json.load(file)
    except (OSError, json.JSONDecodeError) as exc:
        _config_logger.warning(
            "Failed to load %s: %s",
            settings_path,
            exc,
        )
        return {}

    if not isinstance(data, dict):
        return {}

    return data


RUNTIME_SETTINGS: dict[str, Any] = load_runtime_settings()
