# cli/commands/context_rank.py

"""Sous-commande ``forge context-rank``.

Benchmark de ranking de contexte : évalue les stratégies
lexical / bm25 / sbert / hybrid sur un dataset de requêtes.

La logique métier est entièrement déléguée à
``forgecode.benchmarks.context_ranking.run``. Ce module ne fait que
le branchement Typer (rétro-compatibilité avec ``allow_extra_args``).
"""

from __future__ import annotations

import typer


def context_rank(ctx: typer.Context) -> None:
    """Wrapper Typer autour de ``context_ranking.run.main``.

    Les arguments sont récupérés via ``ctx.args`` (grâce à
    ``allow_extra_args=True`` + ``ignore_unknown_options=True``).
    """
    from forgecode.benchmarks.context_ranking import run as _run

    argv = list(ctx.args) if ctx.args else []
    exit_code = _run.main(argv)
    raise typer.Exit(code=exit_code)
