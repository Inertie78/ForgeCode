# cli/commands/benchmark.py

"""
Commande ``forge benchmark`` — benchmark agentique (orch, llm, simple).

Wrapper autour de ``forgecode.benchmarks.agentic.run.main``.
"""

from __future__ import annotations

import typer

from forgecode.benchmarks.agentic.run import main as agentic_main
from forgecode.cli.wrappers import wrap_argparse_cli


def benchmark(ctx: typer.Context) -> None:
    """Lance le benchmark agentique (voir ``--help`` pour les options)."""
    raise typer.Exit(agentic_main(ctx.args))


# Note : on garde wrap_argparse_cli pour usage programmatique si besoin.
_ = wrap_argparse_cli  # évite "unused import" sans le supprimer
