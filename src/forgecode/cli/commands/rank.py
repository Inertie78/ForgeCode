# cli/commands/rank.py

"""
Commande ``forge rank`` — classement pondéré des modèles.

Wrapper autour de ``forgecode.benchmarks.ranking.run.main``.
"""

from __future__ import annotations

import typer

from forgecode.benchmarks.ranking.run import main as ranking_main


def rank(ctx: typer.Context) -> None:
    """Génère le classement pondéré (voir ``--help`` pour les options)."""
    raise typer.Exit(ranking_main(ctx.args))
