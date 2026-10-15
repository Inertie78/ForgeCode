# cli/commands/version.py

"""
Commande ``forge version`` — affiche la version de ForgeCode.
"""

from __future__ import annotations

import sys

import typer


def version() -> None:
    """Affiche la version de ForgeCode et de Python."""
    import forgecode

    typer.echo(f"ForgeCode {forgecode.__version__}")
    typer.echo(f"Python {sys.version.split()[0]}")
