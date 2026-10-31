# cli/commands/summary.py

"""Commande ``forge summary`` — résumé déterministe d'un projet Python.

Expose ``core.indexer`` en ligne de commande :

    forge summary [ROOT] [--format markdown|json] [--output FILE]

- ``ROOT`` : répertoire du projet (défaut : CWD)
- ``--format`` : ``markdown`` (humain) ou ``json`` (machine)
- ``--output`` : fichier de destination (défaut : stdout)
"""

from __future__ import annotations

from pathlib import Path
from typing import Literal

import typer

from forgecode.core.indexer import (
    build_project_summary,
    render_json,
    render_markdown,
)

OutputFormat = Literal["markdown", "json"]


def summary(
    root: Path = typer.Argument(
        Path("."),
        help="Répertoire du projet à analyser.",
        resolve_path=True,
    ),
    output_format: OutputFormat = typer.Option(
        "markdown",
        "--format",
        "-f",
        help="Format de sortie : markdown ou json.",
        case_sensitive=False,
    ),
    output: Path | None = typer.Option(
        None,
        "--output",
        "-o",
        help="Fichier de destination (défaut : stdout).",
    ),
) -> None:
    """Génère un résumé déterministe du projet."""
    if not root.exists():
        typer.echo(f"error: root not found: {root}", err=True)
        raise typer.Exit(code=1)

    try:
        project_summary = build_project_summary(str(root))
    except Exception as exc:  # noqa: BLE001 — CLI boundary
        typer.echo(f"error: {exc}", err=True)
        raise typer.Exit(code=1) from exc

    rendered = (
        render_markdown(project_summary)
        if output_format == "markdown"
        else render_json(project_summary)
    )

    if output is not None:
        try:
            output.write_text(rendered, encoding="utf-8")
        except OSError as exc:
            typer.echo(f"error: cannot write {output}: {exc}", err=True)
            raise typer.Exit(code=1) from exc
        typer.echo(f"summary written to {output}", err=True)
    else:
        typer.echo(rendered)

    raise typer.Exit(code=0)
