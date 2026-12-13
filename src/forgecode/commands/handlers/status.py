# commands/handlers/status.py

"""Handler de la commande ``status`` (TUI only).

Affiche l'état de la session : mode, budget, mémoire, follow.
"""

from __future__ import annotations

from forgecode.commands.context import CommandContext


def status_handler(ctx: CommandContext, _args: str) -> None:
    """Affiche l'état actuel de la session TUI."""
    state = ctx.state
    if state is None:
        ctx.render("status indisponible hors TUI")
        return
    ctx.render(
        f"mode={state.mode} budget={state.budget_used}/{state.budget_max} "
        f"mémoire={'on' if state.memory_on else 'off'} "
        f"follow={'ON' if state.follow_on else 'OFF'}"
    )
