# commands/handlers/mode.py

"""Handler de la commande ``mode`` (TUI only)."""

from __future__ import annotations

from forgecode.commands.context import CommandContext

_VALID_MODES = ("react", "auto", "autonomous")


def mode_handler(ctx: CommandContext, args: str) -> None:
    """Change le mode d'exécution de la TUI."""
    mode = args.strip()
    if mode not in _VALID_MODES:
        ctx.render(f"usage: /mode {'|'.join(_VALID_MODES)}")
        return
    state = ctx.state
    if state is None:
        ctx.render("mode indisponible hors TUI")
        return
    state.mode = mode
    ctx.render(f"mode → {mode}")
