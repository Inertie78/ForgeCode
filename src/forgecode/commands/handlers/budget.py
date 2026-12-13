# commands/handlers/budget.py

"""Handler de la commande ``budget`` (TUI only)."""

from __future__ import annotations

from forgecode.commands.context import CommandContext


def budget_handler(ctx: CommandContext, args: str) -> None:
    """Change le budget max d'itérations de la TUI."""
    raw = args.strip()
    if not raw.isdigit():
        ctx.render("usage: /budget <n>")
        return
    state = ctx.state
    if state is None:
        ctx.render("budget indisponible hors TUI")
        return
    state.budget_max = int(raw)
    ctx.render(f"budget max → {raw}")
