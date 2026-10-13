# benchmarks/agentic/run/parser.py

"""Construction du parser argparse + validation des arguments."""

from __future__ import annotations

import argparse
from pathlib import Path

from forgecode.benchmarks.agentic.harness import (
    DEFAULT_MAX_DEBUG_ATTEMPTS,
    DEFAULT_RUNS,
    DEFAULT_SANDBOX_TIMEOUT_S,
    DEFAULT_WARMUP,
)
from forgecode.benchmarks.agentic.orch_spec import DEFAULT_MODELS_CONFIG
from forgecode.benchmarks.agentic.spec import DEFAULT_SPECS_PATH

from .errors import CLIError


def build_parser() -> argparse.ArgumentParser:
    """Construit le parser argparse."""
    parser = argparse.ArgumentParser(
        prog="python -m benchmarks.agentic.run",
        description=(
            "Benchmark agentique ForgeCode (workflows multi-agents)."
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=(
            "Exemples :\n"
            "  # Lister les specs disponibles\n"
            "  python -m benchmarks.agentic.run --list-specs\n"
            "\n"
            "  # Lister les tâches\n"
            "  python -m benchmarks.agentic.run --list-tasks\n"
            "\n"
            "  # Run ciblé sur 1 spec et 1 tâche\n"
            "  python -m benchmarks.agentic.run --spec ollama-llama3.1 "
            "--task fibonacci\n"
            "\n"
            "  # Run complet\n"
            "  python -m benchmarks.agentic.run --runs 3\n"
        ),
    )

    parser.add_argument(
        "--spec",
        metavar="SPEC_ID",
        help="Exécuter une seule spec (défaut : toutes)",
    )
    parser.add_argument(
        "--mode",
        choices=["llm", "llm-prod", "orch"],
        default="llm",
        help="Mode : llm (défaut) ou orch (via AgentOrchestrator)",
    )
    parser.add_argument(
        "--spec-orch",
        metavar="SPEC_ID",
        help="Exécuter une seule orch spec (mode orch)",
    )
    parser.add_argument(
        "--models-config",
        type=Path,
        default=None,
        metavar="PATH",
        help=f"Fichier models.json (défaut : {DEFAULT_MODELS_CONFIG})",
    )
    parser.add_argument(
        "--task",
        metavar="TASK_ID",
        help="Exécuter une seule tâche (défaut : toutes)",
    )
    parser.add_argument(
        "--specs-file",
        metavar="PATH",
        type=Path,
        default=None,
        help=(
            f"Fichier de specs custom "
            f"(défaut : {DEFAULT_SPECS_PATH.name})"
        ),
    )
    parser.add_argument(
        "--runs",
        type=int,
        default=DEFAULT_RUNS,
        help=f"Runs mesurés par cellule (défaut : {DEFAULT_RUNS})",
    )
    parser.add_argument(
        "--warmup",
        type=int,
        default=DEFAULT_WARMUP,
        help=f"Warmups jetés par cellule (défaut : {DEFAULT_WARMUP})",
    )
    parser.add_argument(
        "--max-debug",
        type=int,
        default=DEFAULT_MAX_DEBUG_ATTEMPTS,
        metavar="N",
        help=(
            f"Itérations debugger max par workflow "
            f"(défaut : {DEFAULT_MAX_DEBUG_ATTEMPTS})"
        ),
    )
    parser.add_argument(
        "--timeout",
        type=float,
        default=DEFAULT_SANDBOX_TIMEOUT_S,
        metavar="S",
        help=(
            f"Timeout sandbox par exécution en secondes "
            f"(défaut : {DEFAULT_SANDBOX_TIMEOUT_S})"
        ),
    )
    parser.add_argument(
        "--no-save",
        action="store_true",
        help="Ne pas écrire report.md ni runs/*.json",
    )
    parser.add_argument(
        "--list-specs",
        action="store_true",
        help="Lister les specs disponibles et quitter",
    )
    parser.add_argument(
        "--list-tasks",
        action="store_true",
        help="Lister les tâches disponibles et quitter",
    )
    parser.add_argument(
        "-q",
        "--quiet",
        action="store_true",
        help="Supprimer la progression (utile en arrière-plan)",
    )

    return parser


def _validate_args(args: argparse.Namespace) -> None:
    """Valide les arguments numériques. Lève CLIError si invalide."""
    if args.runs < 1:
        raise CLIError("--runs doit être >= 1")
    if args.warmup < 0:
        raise CLIError("--warmup doit être >= 0")
    if args.max_debug < 0:
        raise CLIError("--max-debug doit être >= 0")
    if args.timeout <= 0:
        raise CLIError("--timeout doit être > 0")
