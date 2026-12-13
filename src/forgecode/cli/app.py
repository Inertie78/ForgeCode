# cli/app.py

"""Point d'entrée du CLI unifié ``forge``.

Les commandes migrées au registre unifié (ADR-008) sont générées
automatiquement depuis ``build_default_registry()``. Les commandes
legacy (benchmark, rank, context-rank, init, memory, summary, chat)
restent branchées manuellement jusqu'à leur migration.

Ordre de priorité en cas de collision : registre > legacy.
"""

from __future__ import annotations

import asyncio
import sys
from collections.abc import Callable

import typer

from forgecode.cli.commands import benchmark as cmd_benchmark
from forgecode.cli.commands import chat as cmd_chat
from forgecode.cli.commands import context_rank as cmd_context_rank
from forgecode.cli.commands import init as cmd_init
from forgecode.cli.commands import memory as cmd_memory
from forgecode.cli.commands import rank as cmd_rank
from forgecode.cli.commands import summary as cmd_summary
from forgecode.commands import Command, build_default_registry
from forgecode.commands.adapters import CliContext
from forgecode.cli.commands import doctor as cmd_doctor


def _launch_tui() -> None:
    """Lance la TUI ForgeCode (forge sans argument)."""
    from forgecode.chat.tui.app import tui_chat

    asyncio.run(tui_chat())


def _make_typer_command(cmd: Command) -> Callable[..., None]:
    """Adapte un ``Command`` du registre en commande Typer.

    Le handler reçoit ``args`` (arguments bruts joints par espace).
    En CLI one-shot, on utilise ``CliContext(echo=typer.echo)``.
    """
    def _typer_cmd(
        args: list[str] = typer.Argument(None, help="Arguments bruts"),
    ) -> None:
        ctx = CliContext(echo=typer.echo)
        raw = " ".join(args) if args else ""
        result = cmd.handler(ctx, raw)
        if result is not None:
            asyncio.run(result)  # type: ignore[arg-type]

    _typer_cmd.__name__ = f"cmd_{cmd.name.replace('.', '_').replace('-', '_')}"
    _typer_cmd.__doc__ = cmd.help or cmd.summary
    return _typer_cmd


app = typer.Typer(
    name="forge",
    help="ForgeCode — outils agentiques pour assistants IA locaux.",
    no_args_is_help=False,
    add_completion=False,
    rich_markup_mode=None,
)

# ─── Commandes migrées (registre, priorité) ─────────────────────────────
_registry = build_default_registry()
for _cmd in _registry.list("cli"):
    app.command(
        name=_cmd.name,
        help=_cmd.summary,
        context_settings={
            "allow_extra_args": True,
            "ignore_unknown_options": True,
        },
    )(_make_typer_command(_cmd))

# ─── Commandes legacy (non encore migrées) ──────────────────────────────
_legacy_names = {c.name for c in _registry.all()}

if "chat" not in _legacy_names:
    app.command(name="chat", help="Lance la TUI ForgeCode (alias).")(
        cmd_chat.chat
    )

if "benchmark" not in _legacy_names:
    app.command(
        name="benchmark",
        help="Lance le benchmark agentique (orch, llm, simple).",
        context_settings={
            "allow_extra_args": True,
            "ignore_unknown_options": True,
            "help_option_names": [],
        },
    )(cmd_benchmark.benchmark)

if "rank" not in _legacy_names:
    app.command(
        name="rank",
        help="Génère le classement pondéré des modèles.",
        context_settings={
            "allow_extra_args": True,
            "ignore_unknown_options": True,
            "help_option_names": [],
        },
    )(cmd_rank.rank)

if "context-rank" not in _legacy_names:
    app.command(
        name="context-rank",
        help="Benchmark de ranking de contexte (lexical/bm25/sbert/hybrid).",
        context_settings={
            "allow_extra_args": True,
            "ignore_unknown_options": True,
            "help_option_names": [],
        },
    )(cmd_context_rank.context_rank)

if "init" not in _legacy_names:
    app.command(name="init", help="Prépare un projet pour ForgeCode.")(
        cmd_init.init
    )

# memory est un sous-Typer : on le garde tel quel jusqu'à migration
if "memory" not in _legacy_names:
    app.add_typer(cmd_memory.memory_app, name="memory")

if "summary" not in _legacy_names:
    app.command(name="summary")(cmd_summary.summary)

if "doctor" not in _legacy_names:
    app.command(name="doctor", help="Diagnostique l'environnement.")(
        cmd_doctor.doctor
    )

@app.callback(invoke_without_command=True)
def _root_callback(ctx: typer.Context) -> None:
    """Callback racine : lance la TUI si aucune sous-commande."""
    if ctx.invoked_subcommand is None:
        _launch_tui()
        sys.exit(0)

def main() -> None:
    """Point d'entrée du binaire ``forge`` (déclaré dans pyproject.toml)."""
    app()

if __name__ == "__main__":
    main()
