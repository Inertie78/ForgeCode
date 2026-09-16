# core/constants.py

from __future__ import annotations

from pathlib import Path
from typing import Final
import os

# Project paths
PROJECT_ROOT: Final[Path] = Path(__file__).resolve().parents[1]
DEFAULT_ENV_FILE: Final[Path] = PROJECT_ROOT / f".env.{os.getenv('ENVIRONMENT', 'dev')}"

# Directories
LOGS_DIR: Final[Path] = PROJECT_ROOT / "logs"
PLUGINS_DIR: Final[Path] = PROJECT_ROOT / "plugins"
PROMPTS_DIR: Final[Path] = PROJECT_ROOT / "prompts"
WORKSPACE_DIR: Final[Path] = PROJECT_ROOT / "workspace"

# Supported file extensions for project indexing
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

# Token / context limits
DEFAULT_MAX_TOKENS: Final[int] = 4096
DEFAULT_CONTEXT_WINDOW: Final[int] = 16384

# Security constants
DANGEROUS_COMMANDS: Final[tuple[str, ...]] = (
    "rm -rf /",
    "rm -rf *",
    "mkfs",
    ":(){ :|:& };:",
)
DEFAULT_SANDBOX_WHITELIST_DIRS: Final[tuple[str, ...]] = ("workspace", "tests")
DEFAULT_SANDBOX_BLACKLIST_DIRS: Final[tuple[str, ...]] = ("/", "/etc", "/usr", "/var")

# Runtime constants
APP_NAME: Final[str] = "ForgeCode"
EVENT_QUEUE_SIZE: Final[int] = 1024
DEFAULT_LOG_LEVEL: Final[str] = "INFO"
