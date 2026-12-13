# commands/handlers/config.py

"""Handler de la commande ``config`` (CLI + TUI)."""

from __future__ import annotations

import json

from forgecode.commands.context import CommandContext
from forgecode.core.config import get_settings


def config_handler(ctx: CommandContext, args: str) -> None:
    """Affiche la configuration active.

    Args:
        ctx: Contexte de rendu.
        args: Arguments bruts. ``--json`` active la sortie JSON.
    """
    as_json = "--json" in args.split()
    settings = get_settings()
    data = settings.model_dump()

    if as_json:
        ctx.render(json.dumps(data, indent=2, default=str))
        return

    ctx.render("Configuration ForgeCode :")
    ctx.render("=" * 40)
    for key, value in sorted(data.items()):
        ctx.render(f"  {key}: {value}")
