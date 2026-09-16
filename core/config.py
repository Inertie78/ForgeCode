# core/config.py

from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path
from typing import Any, Literal

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

from .constants import DEFAULT_ENV_FILE, PROJECT_ROOT


class Settings(BaseSettings):
    """
    Central runtime configuration for ForgeCode.

    Loaded from environment variables and optional .env file.
    Supports multiple runtime profiles (dev, prod, test).
    """

    # ------------------------------------------------------------------
    # Pydantic v2 configuration
    # ------------------------------------------------------------------

    model_config = SettingsConfigDict(
        env_file=DEFAULT_ENV_FILE,
        env_file_encoding="utf-8",
        case_sensitive=False,
    )

    # ------------------------------------------------------------------
    # Core
    # ------------------------------------------------------------------

    app_name: str = Field(
        default="ForgeCode",
        description="Application name",
    )

    environment: Literal["dev", "prod", "test"] = Field(
        default="dev",
        description="Runtime environment profile",
    )

    debug: bool = Field(
        default=True,
        description="Enable debug mode",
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

    @field_validator("debug", mode="before")
    @classmethod
    def set_debug_from_env(
        cls,
        value: Any,
        info: Any,
    ) -> bool:
        """
        Determine debug mode from the environment profile
        when no explicit value was supplied.
        """
        environment = info.data.get(
            "environment",
            "dev",
        )

        if value is not None:
            return bool(value)

        return environment == "dev"

    @field_validator(
        "logs_dir",
        "workspace_dir",
        mode="before",
    )
    @classmethod
    def ensure_paths(
        cls,
        value: Any,
        info: Any,
    ) -> Path:
        """
        Convert paths to Path objects, resolve relative paths
        against project_root and ensure their directories exist.
        """
        root_value = info.data.get(
            "project_root",
            PROJECT_ROOT,
        )

        root = (
            Path(root_value)
            if not isinstance(root_value, Path)
            else root_value
        )

        path = (
            Path(value)
            if isinstance(value, str)
            else value
        )

        if not isinstance(path, Path):
            path = Path(path)

        if not path.is_absolute():
            path = root / path

        path.mkdir(
            parents=True,
            exist_ok=True,
        )

        return path


# ----------------------------------------------------------------------
# SETTINGS SINGLETON
# ----------------------------------------------------------------------

@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """
    Return a singleton Settings instance.
    """
    return Settings()


# ----------------------------------------------------------------------
# RUNTIME SETTINGS
# ----------------------------------------------------------------------

def load_runtime_settings() -> dict[str, Any]:
    """
    Load JSON-based runtime settings from config/settings.json.

    This complements Pydantic Settings, which handles environment
    variables and the optional .env file.
    """
    settings_path = Path(
        "config",
        "settings.json",
    )

    if not settings_path.exists():
        return {}

    with settings_path.open(
        "r",
        encoding="utf-8",
    ) as file:
        data = json.load(file)

    if not isinstance(data, dict):
        return {}

    return data


RUNTIME_SETTINGS: dict[str, Any] = load_runtime_settings()
