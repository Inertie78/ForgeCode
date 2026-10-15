# cli/commands/config.py

"""
Commande ``forge config`` — affiche la configuration ForgeCode.
"""

from __future__ import annotations

import json

import typer

from forgecode.core.config import get_settings


def config(
    as_json: bool = typer.Option(
        False,
        "--json",
        help="Afficher la configuration au format JSON.",
    ),
) -> None:
    """Affiche la configuration active de ForgeCode."""
    settings = get_settings()

    # Pydantic Settings → dict
    data = settings.model_dump()

    if as_json:
        typer.echo(json.dumps(data, indent=2, default=str))
        return

    typer.echo("Configuration ForgeCode :")
    typer.echo("=" * 40)
    for key, value in sorted(data.items()):
        typer.echo(f"  {key}: {value}")
