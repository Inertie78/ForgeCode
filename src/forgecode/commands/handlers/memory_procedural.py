# commands/handlers/memory_procedural.py

"""Handler de la commande ``memory.procedural`` (TUI only).

Sous-commandes : stats, forget <id>, show <id>.

Contrat du memory manager (cf. ``memory_cmds.py`` legacy) :
    - ``mem.stats()`` → async, retourne ``{"total": int, "corrupted_seen": int}``
    - ``mem.forget(record_id)`` → async, side-effect
    - ``mem.get(record_id)`` → async, retourne ``Record | None``
"""

from __future__ import annotations

from typing import Any

from forgecode.commands.context import CommandContext


async def memory_procedural_handler(ctx: CommandContext, args: str) -> None:
    """Gère les sous-commandes ``/memory procedural``."""
    parts = args.split(maxsplit=1)
    sub = parts[0] if parts else ""
    rest = parts[1] if len(parts) > 1 else ""

    if sub == "stats":
        await _stats(ctx)
    elif sub == "forget":
        await _forget(ctx, rest)
    elif sub == "show":
        await _show(ctx, rest)
    else:
        ctx.render(
            "usage: /memory procedural stats|forget <id>|show <id>"
        )


async def _get_memory(ctx: CommandContext) -> Any | None:
    """Charge la mémoire procédurale (lazy)."""
    try:
        from forgecode.memory.procedural import (
            build_default_procedural_memory,
        )
        return build_default_procedural_memory()
    except Exception as exc:  # noqa: BLE001
        ctx.render(f"mémoire procédurale indisponible : {exc}")
        return None


async def _stats(ctx: CommandContext) -> None:
    mem = await _get_memory(ctx)
    if mem is None:
        return
    try:
        stats = await mem.stats()
    except Exception as exc:  # noqa: BLE001
        ctx.render(f"erreur: {exc}")
        return
    ctx.render(
        f"mémoire procédurale : {stats.get('total', 0)} record(s), "
        f"{stats.get('corrupted_seen', 0)} corrompu(s)"
    )


async def _forget(ctx: CommandContext, record_id: str) -> None:
    if not record_id:
        ctx.render("usage: /memory procedural forget <id>")
        return
    mem = await _get_memory(ctx)
    if mem is None:
        return
    try:
        await mem.forget(record_id)
        ctx.render(f"record {record_id} supprimé")
    except Exception as exc:  # noqa: BLE001
        ctx.render(f"erreur: {exc}")


async def _show(ctx: CommandContext, record_id: str) -> None:
    if not record_id:
        ctx.render("usage: /memory procedural show <id>")
        return
    mem = await _get_memory(ctx)
    if mem is None:
        return
    try:
        record = await mem.get(record_id)
    except Exception as exc:  # noqa: BLE001
        ctx.render(f"erreur: {exc}")
        return
    if record is None:
        ctx.render(f"record {record_id} introuvable")
        return
    files_count = len(getattr(record, "files_touched", []))
    ctx.render(
        f"record {record_id} :\n"
        f"  objective    : {getattr(record, 'objective', '')}\n"
        f"  outcome      : {getattr(record, 'outcome', '')}\n"
        f"  files_touched: {files_count}\n"
        f"  timestamp    : {getattr(record, 'timestamp', '')}"
    )
