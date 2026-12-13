# commands/handlers/files.py

"""Handler de la commande ``files`` (TUI only).

Scanne le workspace courant et affiche les fichiers (max 50).
"""

from __future__ import annotations

from pathlib import Path

from forgecode.commands.context import CommandContext


def files_handler(ctx: CommandContext, _args: str) -> None:
    """Liste les fichiers du workspace (ADR-017 : args ignorés)."""
    workspace = Path("workspace").resolve()
    if not workspace.exists():
        ctx.render(f"workspace introuvable : {workspace}")
        return
    try:
        files = sorted(
            p.relative_to(workspace)
            for p in workspace.rglob("*")
            if p.is_file() and not p.name.startswith(".")
        )
    except Exception as exc:  # noqa: BLE001
        ctx.render(f"erreur scan: {exc}")
        return
    if not files:
        ctx.render("aucun fichier dans le workspace")
        return
    lines = [f"Fichiers du workspace ({len(files)}) :"]
    for f in files[:50]:
        lines.append(f"  · {f}")
    if len(files) > 50:
        lines.append(f"  ... et {len(files) - 50} autres")
    ctx.render("\n".join(lines))
