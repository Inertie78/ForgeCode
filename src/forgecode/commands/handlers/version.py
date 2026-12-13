# commands/handlers/version.py

"""Handler de la commande ``version`` (CLI + TUI)."""

from __future__ import annotations

import sys

from forgecode.commands.context import CommandContext


def version_handler(ctx: CommandContext, _args: str) -> None:
    """Affiche la version de ForgeCode et de Python.

    Format identique à l'ancien ``cli/commands/version.py`` pour
    garantir la rétro-compatibilité des sorties (snapshot tests).
    """
    import forgecode

    ctx.render(f"ForgeCode {forgecode.__version__}")
    ctx.render(f"Python {sys.version.split()[0]}")
