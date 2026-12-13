# commands/handlers/chat.py

"""Handler de la commande ``chat`` (CLI only).

Lance la TUI ForgeCode. Le ``launch_tui`` est **injecté** (ADR-027)
pour éviter un cycle d'import : ``forgecode.commands`` ne doit pas
importer ``forgecode.chat.tui``.
"""

from __future__ import annotations

from collections.abc import Callable

from forgecode.commands.context import CommandContext

TuiLauncher = Callable[[], None]


def make_chat_handler(launch_tui: TuiLauncher) -> Callable[[CommandContext, str], None]:
    """Factory : crée un handler ``chat`` avec ``launch_tui`` injecté.

    Args:
        launch_tui: Fonction qui lance la TUI (injectée par ``cli/app.py``).

    Returns:
        Un handler ``(ctx, args) -> None`` utilisable dans le registre.
    """
    def chat_handler(ctx: CommandContext, _args: str) -> None:
        """Lance la TUI ForgeCode."""
        try:
            launch_tui()
        except Exception as exc:  # noqa: BLE001
            ctx.render(f"erreur TUI : {exc}")
    return chat_handler
