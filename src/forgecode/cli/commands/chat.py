# cli/commands/chat.py

"""
Commande ``forge chat`` — chat interactif ForgeCode.
"""

from __future__ import annotations

import asyncio

import typer

from forgecode.chat.runtime.chat_loop import interactive_chat
from forgecode.core.config import get_settings
from forgecode.core.logger import LoggerManager


def _run_async(coro):
    """Lance une coroutine même si un event loop existe déjà."""
    try:
        loop = asyncio.get_event_loop()
        if loop.is_running():
            return asyncio.ensure_future(coro)
        return loop.run_until_complete(coro)
    except RuntimeError:
        return asyncio.run(coro)


def chat(
    auto: bool = typer.Option(False, "--auto", help="Activer le mode autonome."),
) -> None:
    """Lance le chat interactif ForgeCode."""
    settings = get_settings()
    logger = LoggerManager.get_logger("forgecode.cli.chat")
    logger.info(f"🔍 Starting {settings.app_name} in {settings.environment} mode")
    _run_async(interactive_chat(auto=auto))
