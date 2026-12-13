# commands/handlers/run.py

"""Handler de la commande ``run`` (TUI only).

Lance un run autonome dans la session TUI courante.
"""

from __future__ import annotations

from forgecode.commands.context import CommandContext


async def run_handler(ctx: CommandContext, args: str) -> None:
    """Lance un run autonome (ADR-016).

    Args:
        ctx: Contexte de rendu.
        args: Objectif utilisateur (texte libre).
    """
    objective = args.strip()
    if not objective:
        ctx.render("usage: /run <objective>")
        return

    if not ctx.is_interactive():
        ctx.render(
            "run est TUI-only. "
            "Utilisez 'forge chat -p \"...\" --autonomous' pour un run one-shot."
        )
        return

    state = ctx.state
    mode = state.mode if state is not None else "autonomous"
    await ctx.run_objective(objective, mode)
