# core/constants.py

from __future__ import annotations

import os
from pathlib import Path
from typing import Final, Literal

# ----------------------------------------------------------------------
# PATHS
# ----------------------------------------------------------------------

PROJECT_ROOT: Final[Path] = Path(__file__).resolve().parents[1]

# ----------------------------------------------------------------------
# ENVIRONMENT RESOLUTION
# ----------------------------------------------------------------------

# Type Literal exportable
EnvironmentLiteral = Literal["dev", "debug", "prod", "test"]

# Environnements supportés
_VALID_ENVIRONMENTS: Final[frozenset[str]] = frozenset({
    "dev",
    "debug",
    "prod",
    "test",
})

_DEFAULT_ENVIRONMENT: Final[EnvironmentLiteral] = "dev"


def _resolve_environment() -> EnvironmentLiteral:
    """
    Détermine l'environnement courant depuis ENVIRONMENT.

    Retourne 'dev' si la variable est absente ou invalide.
    Avertit (via warnings) si la valeur est inconnue.
    """
    raw = os.getenv("ENVIRONMENT", "").strip().lower()

    if not raw:
        return _DEFAULT_ENVIRONMENT

    if raw not in _VALID_ENVIRONMENTS:
        import warnings
        warnings.warn(
            f"Unknown ENVIRONMENT='{raw}'. "
            f"Valid values: {sorted(_VALID_ENVIRONMENTS)}. "
            f"Falling back to '{_DEFAULT_ENVIRONMENT}'.",
            stacklevel=3,
        )
        return _DEFAULT_ENVIRONMENT

    # cast explicite pour Pyright : on sait que raw ∈ _VALID_ENVIRONMENTS
    return raw  # type: ignore[return-value]



def _resolve_env_file() -> Path | None:
    """
    Résout le chemin du fichier .env à charger.

    Priorité :
        1. .env.{ENVIRONMENT}  (ex: .env.test, .env.dev)
        2. .env.example        (fallback documenté)
        3. None                (aucun fichier → défauts Pydantic)

    Avertit si le fichier spécifique à l'environnement est absent.
    """
    import warnings

    environment = _resolve_environment()
    env_file = PROJECT_ROOT / f".env.{environment}"

    if env_file.exists():
        return env_file

    # Fichier spécifique manquant → avertir
    warnings.warn(
        f"Environment file '{env_file.name}' not found. "
        f"Looking for fallback...",
        stacklevel=3,
    )

    # Fallback 1 : .env.example (template versionné)
    example_file = PROJECT_ROOT / ".env.example"
    if example_file.exists():
        return example_file

    # Fallback 2 : rien → Pydantic utilise les défauts du code
    warnings.warn(
        "No .env file found (neither .env.{env} nor .env.example). "
        "Using Pydantic defaults.",
        stacklevel=3,
    )
    return None


# Environnement résolu au chargement du module
ENVIRONMENT: Final[EnvironmentLiteral] = _resolve_environment()
DEFAULT_ENV_FILE: Final[Path | None] = _resolve_env_file()

# ----------------------------------------------------------------------
# DIRECTORIES
# ----------------------------------------------------------------------

LOGS_DIR: Final[Path] = PROJECT_ROOT / "logs"
PLUGINS_DIR: Final[Path] = PROJECT_ROOT / "plugins"
PROMPTS_DIR: Final[Path] = PROJECT_ROOT / "prompts"
WORKSPACE_DIR: Final[Path] = PROJECT_ROOT / "workspace"

# ----------------------------------------------------------------------
# SUPPORTED EXTENSIONS
# ----------------------------------------------------------------------

SUPPORTED_CODE_EXTENSIONS: Final[tuple[str, ...]] = (
    ".py",
    ".ts",
    ".tsx",
    ".js",
    ".jsx",
    ".java",
    ".go",
    ".rs",
    ".cpp",
    ".c",
    ".cs",
    ".php",
    ".rb",
    ".swift",
)

# ----------------------------------------------------------------------
# LIMITS
# ----------------------------------------------------------------------

DEFAULT_MAX_TOKENS: Final[int] = 4096
DEFAULT_CONTEXT_WINDOW: Final[int] = 16384

# ----------------------------------------------------------------------
# SECURITY
# ----------------------------------------------------------------------

DANGEROUS_COMMANDS: Final[tuple[str, ...]] = (
    "rm -rf /",
    "rm -rf *",
    "mkfs",
    ":(){ :|:& };:",
)

DEFAULT_SANDBOX_WHITELIST_DIRS: Final[tuple[str, ...]] = (
    "workspace",
    "tests",
)

DEFAULT_SANDBOX_BLACKLIST_DIRS: Final[tuple[str, ...]] = (
    "/",
    "/etc",
    "/usr",
    "/var",
)

# ----------------------------------------------------------------------
# RUNTIME
# ----------------------------------------------------------------------

APP_NAME: Final[str] = "ForgeCode"
EVENT_QUEUE_SIZE: Final[int] = 1024
DEFAULT_LOG_LEVEL: Final[str] = "INFO"
