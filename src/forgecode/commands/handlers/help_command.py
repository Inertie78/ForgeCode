# commands/handlers/help_command.py

"""Handler de la commande ``help`` (CLI + TUI).

Affiche la liste des commandes disponibles depuis le registre.
"""

from __future__ import annotations

from forgecode.commands.context import CommandContext

# pylint: disable=cyclic-import
# Cycle apparent : commands → specs.help_command → handlers.help_command
# → commands (import lazy dans la fonction). Pas de cycle à l'exécution.


def help_handler(ctx: CommandContext, _args: str) -> None:
    """Affiche la liste des commandes (registre + legacy TUI)."""
    from forgecode.commands import build_default_registry  # lazy

    registry = build_default_registry()
    transport = "tui" if ctx.is_interactive() else "cli"

    ctx.render("Commandes disponibles :")
    for cmd in registry.list(transport):
        ctx.render(f"  {cmd.name:<28} {cmd.summary}")

    if transport == "tui":
        ctx.render("")
        ctx.render("Commandes TUI legacy :")
        ctx.render("  /quit ou /exit                  Quitter la TUI")
