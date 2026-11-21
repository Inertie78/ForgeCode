# cli/app.py

"""
Point d'entrée du CLI unifié ``forge``.

Sous-commandes :
    - forge chat         → chat interactif
    - forge benchmark    → benchmark agentique (orch, llm, simple)
    - forge rank         → classement pondéré
    - forge context-rank → benchmark de ranking de contexte (lexical/bm25/sbert/hybrid)
    - forge config       → configuration active
    - forge version      → version
    - forge memory       → mémoire long-terme (stats/search/prune/clear/download-model)
"""

from __future__ import annotations

import typer

from forgecode.cli.commands import benchmark as cmd_benchmark
from forgecode.cli.commands import chat as cmd_chat
from forgecode.cli.commands import config as cmd_config
from forgecode.cli.commands import context_rank as cmd_context_rank
from forgecode.cli.commands import doctor as cmd_doctor
from forgecode.cli.commands import init as cmd_init
from forgecode.cli.commands import memory as cmd_memory
from forgecode.cli.commands import rank as cmd_rank
from forgecode.cli.commands import version as cmd_version
from forgecode.cli.commands import summary as cmd_summary



app = typer.Typer(
    name="forge",
    help="ForgeCode — outils agentiques pour assistants IA locaux.",
    no_args_is_help=True,
    add_completion=False,
    rich_markup_mode=None,
)

# Commandes
app.command(name="chat", help="Lance le chat interactif ForgeCode.")(cmd_chat.chat)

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

# init
app.command(
    name="init",
    help="Prépare un projet pour ForgeCode (wizard 4 étapes).",
)(cmd_init.init)

# doctor
app.command(
    name="doctor",
    help="Diagnostique l'environnement ForgeCode.",
)(cmd_doctor.doctor)

app.command(name="version", help="Affiche la version de ForgeCode.")(cmd_version.version)

app.add_typer(cmd_memory.memory_app, name="memory")

app.command(name="summary")(cmd_summary.summary)

def main() -> int:
    """Point d'entrée console (utilisé par ``[project.scripts]``)."""
    app()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
