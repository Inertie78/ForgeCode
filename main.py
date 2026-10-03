# main.py

import asyncio
import typer

from forgecode.chat.runtime.chat_loop import interactive_chat
from forgecode.core.logger import LoggerManager
from forgecode.core.config import get_settings

app = typer.Typer(add_completion=False)


def run_async(coro):
    """
    Lance une coroutine même si un event loop existe déjà.
    Compatible terminal, Textual, Rich, Jupyter, etc.
    """
    try:
        loop = asyncio.get_event_loop()
        if loop.is_running():
            # Event loop déjà actif → on schedule la tâche
            return asyncio.ensure_future(coro)
        else:
            # Aucun event loop → on peut bloquer
            return loop.run_until_complete(coro)
    except RuntimeError:
        # Fallback ultime
        return asyncio.run(coro)


@app.command()
def chat(
    auto: bool = typer.Option(False, "--auto", help="Enable autonomous mode"),
):
    """
    Launch ForgeCode interactive terminal chat.
    """
    settings = get_settings()
    logger = LoggerManager.get_logger("forgecode.main")

    logger.info(f"🔍 Starting {settings.app_name} in {settings.environment} mode")

    # 🚀 Appel sécurisé
    run_async(interactive_chat(auto=auto))


if __name__ == "__main__":
    app()
