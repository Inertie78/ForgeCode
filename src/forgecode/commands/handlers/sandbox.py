# commands/handlers/sandbox.py

"""Handler de la commande ``sandbox`` (CLI + TUI)."""

from __future__ import annotations

from forgecode.commands.context import CommandContext


def sandbox_handler(ctx: CommandContext, _args: str) -> None:
    """Affiche les permissions sandbox disponibles.

    Comportement identique à ``/sandbox`` TUI et à l'ancien
    ``cli/commands/sandbox.py`` (qui n'existait pas en CLI — la
    commande est nouvelle côté CLI, mais conserve le format TUI).
    """
    try:
        from forgecode.sandbox.permissions import Permission
    except ImportError:
        ctx.render("sandbox indisponible")
        return

    try:
        perms = list(Permission)
    except Exception as exc:  # noqa: BLE001
        ctx.render(f"erreur: {exc}")
        return

    ctx.render("Permissions sandbox :")
    for p in perms:
        ctx.render(f"  · {p.name} = {p.value}")
    ctx.render("")
    ctx.render("(modifier dans .forge/config.toml ou via FORGECODE_SANDBOX_*)")
