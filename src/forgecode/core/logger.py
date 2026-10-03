# core/logger.py

from __future__ import annotations

import logging
from logging.handlers import RotatingFileHandler
from pathlib import Path
from typing import Optional

from rich.console import Console
from rich.logging import RichHandler

from .config import get_settings
from .constants import APP_NAME, LOGS_DIR

# ---------------------------------------------------------------------------

# Handler spécial pour envoyer les logs dans le panneau "Logs" de l'UI

# ---------------------------------------------------------------------------

class UILogHandler(logging.Handler):
    """
    Custom handler that forwards log messages to the UIState.logs panel.

    ```
    - Avant que l'UI soit prête : les logs sont bufferisés.
    - Quand l'UI est attachée : le buffer est flushé dans ui_state.logs.
    """

    ui_state = None
    _buffer: list[str] = []

    def emit(self, record: logging.LogRecord) -> None:
        try:
            msg = self.format(record)
        except Exception:
            return

        # Découper les logs multi-lignes
        lines = msg.splitlines()

        # UI pas encore prête → buffer
        if UILogHandler.ui_state is None:
            UILogHandler._buffer.extend(lines)
            return

        # UI prête → pousser chaque ligne séparément
        try:
            UILogHandler.ui_state.logs.logs.extend(lines)
        except Exception:
            pass

    @classmethod
    def attach_ui_state(cls, ui_state) -> None:
        """
        Attache l'UI et flush le buffer de logs existant.
        """
        cls.ui_state = ui_state

        if cls._buffer:
            try:
                ui_state.logs.logs.extend(cls._buffer)
            except Exception:
                pass

            cls._buffer.clear()

# ---------------------------------------------------------------------------
# LoggerManager principal
# ---------------------------------------------------------------------------

class LoggerManager:
    """
    Central logging configuration for ForgeCode.

    ```
    - Rich console logging
    - Rotating file logs
    - UI logs (panneau Logs)
    """

    _configured: bool = False

    @classmethod
    def configure(cls) -> None:
        """Configure global logging once."""
        if cls._configured:
            return

        settings = get_settings()
        LOGS_DIR.mkdir(parents=True, exist_ok=True)

        log_level_name = str(settings.log_level).upper()
        log_level = getattr(
            logging,
            log_level_name,
            logging.INFO,
        )

        # ────────────────────────────────────────────────────────────
        # Reset du root logger
        # ────────────────────────────────────────────────────────────
        # basicConfig est un no-op si le root a déjà des handlers.
        # On force la reconfiguration en retirant les handlers existants
        # et en utilisant force=True.
        root = logging.getLogger()
        for handler in root.handlers[:]:
            root.removeHandler(handler)

        # Root logger (console Rich)
        logging.basicConfig(
            level=log_level,
            format="%(message)s",
            datefmt="[%X]",
            handlers=[cls._create_rich_handler()],
            force=True,
        )

        # File handler
        file_handler = cls._create_file_handler(
            LOGS_DIR / f"{APP_NAME.lower()}.log",
            log_level,
        )
        root.addHandler(file_handler)

        # UI handler (panneau Logs)
        ui_handler = UILogHandler()
        ui_handler.setLevel(log_level)
        root.addHandler(ui_handler)

        # ────────────────────────────────────────────────────────────
        # Forcer le niveau du root logger
        # ────────────────────────────────────────────────────────────
        # Sécurité : si un module a fait getLogger().setLevel(DEBUG)
        # avant nous, on l'écrase.
        root.setLevel(log_level)

        cls._configured = True

    @staticmethod
    def _create_rich_handler() -> RichHandler:
        """Create the Rich console logging handler."""
        console = Console()

        return RichHandler(
            console=console,
            rich_tracebacks=True,
            show_time=True,
            show_path=False,
            markup=False,   # ← markup désactivé
        )

    @staticmethod
    def _create_file_handler(
        path: Path,
        level: int,
    ) -> RotatingFileHandler:
        """Create and configure the rotating file handler."""
        handler = RotatingFileHandler(
            path,
            maxBytes=10 * 1024 * 1024,
            backupCount=5,
            encoding="utf-8",
        )

        formatter = logging.Formatter(
            fmt="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
            datefmt="%Y-%m-%d %H:%M:%S",
        )

        handler.setFormatter(formatter)
        handler.setLevel(level)

        return handler

    @classmethod
    def get_logger(
        cls,
        name: Optional[str] = None,
    ) -> logging.Logger:
        """
        Get a configured logger.

        Usage:
            from forgecode.core.logger import LoggerManager

            logger = LoggerManager.get_logger(__name__)
            logger.info("Hello ForgeCode")
        """
        if not cls._configured:
            cls.configure()

        return logging.getLogger(name or APP_NAME)
