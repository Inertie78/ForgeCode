# cli/app.py

"""
Point d'entrée du CLI unifié ``forge``.

Sous-commandes :
    - forge              → TUI ForgeCode (par défaut)
    - forge chat         → alias TUI (rétrocompat)
    - forge benchmark    → benchmark agentique
    - forge rank         → classement pondéré
    - forge context-rank → benchmark de ranking de contexte
    - forge config       → configuration active
    - forge version      → version
    - forge memory       → mémoire long-terme
"""

from __future__ import annotations

import sys

import typer

from forgecode.cli.commands import benchmark as cmd_benchmark
from forgecode.cli.commands import chat as cmd_chat
from forgecode.cli.commands import config as cmd_config
from forgecode.cli.commands import context_rank as cmd_context_rank
from forgecode.cli.commands import doctor as cmd_doctor
from forgecode.cli.commands import init as cmd_init
from forgecode.cli.commands import memory as cmd_memory
from forgecode.cli.commands import rank as cmd_rank
from forgecode.cli.commands import summary as cmd_summary
from forgecode.cli.commands import version as cmd_version


def _launch_tui() -> None:
    """Lance la TUI ForgeCode (forge sans argument)."""
    import asyncio

    from forgecode.chat.tui.app import tui_chat

    asyncio.run(tui_chat())


app = typer.Typer(
    name="forge",
    help="ForgeCode — outils agentiques pour assistants IA locaux.",
    no_args_is_help=False,           # ← changé : on lance la TUI par défaut
    add_completion=False,
    rich_markup_mode=None,
)

# Commandes
app.command(name="chat", help="Lance la TUI ForgeCode (alias).")(cmd_chat.chat)

app.command(
    name="benchmark",
    help="Lance le benchmark agentique (orch, llm, simple).",
    context_settings={
        "allow_extra_args": True,
        "ignore_unknown_options": True,
        "help_option_names": [],
    },
)(cmd_benchmark.benchmark)

app.command(
    name="rank",
    help="Génère le classement pondéré des modèles.",
    context_settings={
        "allow_extra_args": True,
        "ignore_unknown_options": True,
        "help_option_names": [],
    },
)(cmd_rank.rank)

app.command(
    name="context-rank",
    help="Benchmark de ranking de contexte (lexical/bm25/sbert/hybrid).",
    context_settings={
        "allow_extra_args": True,
        "ignore_unknown_options": True,
        "help_option_names": [],
    },
)(cmd_context_rank.context_rank)

app.command(name="config", help="Affiche la configuration active.")(cmd_config.config)
app.command(name="init", help="Prépare un projet pour ForgeCode.")(cmd_init.init)
app.command(name="doctor", help="Diagnostique l'environnement.")(cmd_doctor.doctor)
app.command(name="version", help="Affiche la version.")(cmd_version.version)
app.add_typer(cmd_memory.memory_app, name="memory")
app.command(name="summary")(cmd_summary.summary)


@app.callback(invoke_without_command=True)
def _root_callback(ctx: typer.Context) -> None:
    """Callback racine : lance la TUI si aucune sous-commande n'est fournie."""
    if ctx.invoked_subcommand is None:
        # Aucune sous-commande → lance la TUI
        _launch_tui()
        sys.exit(0)

def main() -> int:
    """Point d'entrée console (utilisé par ``[project.scripts]``)."""
    app()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
