# commands/handlers/model.py

"""Handler de la commande ``model`` (TUI only).

Sous-commandes : list, current, use <name>.
"""

from __future__ import annotations

from typing import Any

from forgecode.commands.context import CommandContext


def model_handler(ctx: CommandContext, args: str) -> None:
    """Gère les sous-commandes ``/model``."""
    parts = args.split(maxsplit=1)
    sub = parts[0] if parts else ""
    rest = parts[1] if len(parts) > 1 else ""

    if sub == "list":
        _list(ctx)
    elif sub == "current":
        _current(ctx)
    elif sub == "use":
        _use(ctx, rest)
    else:
        ctx.render("usage: /model list|current|use <name>")


def _get_manager() -> Any:
    """Charge le model manager (lazy)."""
    from forgecode.chat.tui.config import resolve_models_config
    from forgecode.models.core.bootstrap import load_models_from_config

    path = resolve_models_config()
    return load_models_from_config(str(path))


def _list(ctx: CommandContext) -> None:
    try:
        mgr = _get_manager()
    except Exception as exc:  # noqa: BLE001
        ctx.render(f"model manager indisponible : {exc}")
        return
    try:
        models = mgr.list_models() if hasattr(mgr, "list_models") else []
    except Exception as exc:  # noqa: BLE001
        ctx.render(f"erreur: {exc}")
        return
    if not models:
        ctx.render("aucun modèle chargé")
        return
    lines = ["Modèles disponibles :"]
    for m in models:
        lines.append(f"  · {m}")
    ctx.render("\n".join(lines))


def _current(ctx: CommandContext) -> None:
    try:
        mgr = _get_manager()
    except Exception as exc:  # noqa: BLE001
        ctx.render(f"model manager indisponible : {exc}")
        return
    current = getattr(mgr, "current", None) or getattr(mgr, "default", None)
    if current is None:
        ctx.render("aucun modèle courant")
        return
    ctx.render(f"Modèle courant : {current}")


def _use(ctx: CommandContext, name: str) -> None:
    if not name:
        ctx.render("usage: /model use <name>")
        return
    try:
        mgr = _get_manager()
    except Exception as exc:  # noqa: BLE001
        ctx.render(f"model manager indisponible : {exc}")
        return
    if hasattr(mgr, "set_current"):
        mgr.set_current(name)
        ctx.render(f"modèle → {name}")
    else:
        ctx.render("changement de modèle non supporté")
