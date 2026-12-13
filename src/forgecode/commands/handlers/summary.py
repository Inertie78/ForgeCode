# commands/handlers/summary.py

"""Handler de la commande ``summary`` (CLI only).

Génère un résumé déterministe d'un projet Python.
"""

from __future__ import annotations

from pathlib import Path

from forgecode.commands.context import CommandContext


def summary_handler(ctx: CommandContext, args: str) -> None:
    """Génère un résumé du projet (--format, --output).

    Args:
        ctx: Contexte de rendu.
        args: Arguments bruts (ex: ``. --format json --output out.md``).
    """
    from forgecode.core.indexer import (
        build_project_summary,
        render_json,
        render_markdown,
    )

    # Parse minimal : [root] [--format markdown|json] [--output FILE]
    tokens = args.split()
    root = "."
    output_format = "markdown"
    output_path: Path | None = None

    i = 0
    positional = []
    while i < len(tokens):
        tok = tokens[i]
        if tok in ("--format", "-f") and i + 1 < len(tokens):
            output_format = tokens[i + 1]
            i += 2
        elif tok in ("--output", "-o") and i + 1 < len(tokens):
            output_path = Path(tokens[i + 1])
            i += 2
        else:
            positional.append(tok)
            i += 1

    if positional:
        root = positional[0]

    if output_format not in ("markdown", "json"):
        ctx.render(f"format invalide : {output_format} (markdown|json)")
        return

    try:
        summary = build_project_summary(root)
    except Exception as exc:  # noqa: BLE001
        ctx.render(f"erreur: {exc}")
        return

    if output_format == "json":
        rendered = render_json(summary)
    else:
        rendered = render_markdown(summary)

    if output_path is not None:
        output_path.write_text(rendered, encoding="utf-8")
        ctx.render(f"résumé écrit dans {output_path}")
    else:
        ctx.render(rendered)
