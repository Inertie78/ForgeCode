# commands/handlers/summary.py

"""Handler de la commande ``summary`` (CLI only).

Génère un résumé déterministe d'un projet Python.
"""

from __future__ import annotations

from pathlib import Path
from typing import Literal

from forgecode.commands.context import CommandContext

OutputFormat = Literal["markdown", "json"]


def summary_handler(ctx: CommandContext, args: str) -> None:
    """Génère un résumé du projet (--format, --output)."""
    try:
        root, output_format, output_path = _parse_summary_args(args)
    except ValueError as exc:
        ctx.render(str(exc))
        return

    try:
        summary = _build_summary(root)
    except Exception as exc:  # noqa: BLE001
        ctx.render(f"erreur: {exc}")
        return

    rendered = _render_summary(summary, output_format)
    _emit(ctx, rendered, output_path)


def _parse_summary_args(args: str) -> tuple[str, OutputFormat, Path | None]:
    """Parse ``[root] [--format markdown|json] [--output FILE]``.

    Raises:
        ValueError: format invalide.
    """
    tokens = args.split()
    root = "."
    output_format: OutputFormat = "markdown"
    output_path: Path | None = None
    positional: list[str] = []

    i = 0
    while i < len(tokens):
        tok = tokens[i]
        if tok in ("--format", "-f") and i + 1 < len(tokens):
            output_format = _parse_format(tokens[i + 1])
            i += 2
        elif tok in ("--output", "-o") and i + 1 < len(tokens):
            output_path = Path(tokens[i + 1])
            i += 2
        else:
            positional.append(tok)
            i += 1

    if positional:
        root = positional[0]
    return root, output_format, output_path


def _parse_format(value: str) -> OutputFormat:
    """Valide et normalise le format.

    Raises:
        ValueError: format invalide.
    """
    if value not in ("markdown", "json"):
        raise ValueError(f"format invalide : {value} (markdown|json)")
    return value


def _build_summary(root: str):
    """Construit le résumé (import lazy)."""
    from forgecode.core.indexer import build_project_summary

    return build_project_summary(root)


def _render_summary(summary, output_format: OutputFormat) -> str:
    """Rend le résumé dans le format demandé."""
    from forgecode.core.indexer import render_json, render_markdown

    if output_format == "json":
        return render_json(summary)
    return render_markdown(summary)


def _emit(ctx: CommandContext, rendered: str, output_path: Path | None) -> None:
    """Écrit le rendu (fichier ou contexte)."""
    if output_path is not None:
        output_path.write_text(rendered, encoding="utf-8")
        ctx.render(f"résumé écrit dans {output_path}")
        return
    ctx.render(rendered)
