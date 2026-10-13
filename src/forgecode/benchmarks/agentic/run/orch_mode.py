# benchmarks/agentic/run/orch_mode.py

"""Exécution du benchmark en mode orch."""

from __future__ import annotations

import argparse
import asyncio
import sys
from pathlib import Path
from typing import Optional

from forgecode.benchmarks.agentic.harness import run_benchmark_orch
from forgecode.benchmarks.agentic.orch_spec import (
    DEFAULT_MODELS_CONFIG,
    OrchSpec,
    find_orch_spec,
    load_orch_specs,
)
from forgecode.benchmarks.agentic.report import save_report

from .display import print_summary
from .errors import CLIError
from .loader import _load_tasks_or_raise


# ---------------------------------------------------------------------------
# HELPERS DE _execute_orch
# ---------------------------------------------------------------------------


def _load_orch_specs_or_raise(args: argparse.Namespace) -> list[OrchSpec]:
    """Charge et filtre les orch specs. Lève CLIError si échec."""
    paths = [args.models_config] if args.models_config else [
        DEFAULT_MODELS_CONFIG
    ]
    try:
        specs = load_orch_specs(paths)
    except FileNotFoundError as exc:
        raise CLIError(
            f"Fichier models.json introuvable : {exc}"
        ) from exc

    if args.spec_orch:
        try:
            specs = [find_orch_spec(specs, args.spec_orch)]
        except ValueError as exc:
            raise CLIError(str(exc)) from exc

    return specs


def _print_orch_plan(
    specs: list[OrchSpec],
    tasks: list[dict],
    runs: int,
) -> None:
    """Affiche le plan avant exécution (mode orch)."""
    print("📋 Plan (mode orch) :")
    print(f"  Configs : {len(specs)}")
    print(f"  Tâches  : {len(tasks)}")
    print(f"  Runs    : {runs} par cellule")
    print()
    for spec in specs:
        print(f"  🔧 {spec.spec_id} → {spec.models_config_path}")
    print()


def _save_orch_report(
    cells: list,
    args: argparse.Namespace,
) -> tuple[Optional[Path], Optional[Path], int]:
    """
    Sauvegarde le rapport orch.

    Returns:
        (report_path, json_path, exit_code) — exit_code != 0 si échec.
    """
    if args.no_save:
        return None, None, 0

    try:
        report_path, json_path = save_report(
            cells,
            runs=args.runs,
            warmup=args.warmup,
        )
    except OSError as exc:
        print(f"❌ Écriture impossible : {exc}", file=sys.stderr)
        return None, None, 1

    return report_path, json_path, 0


# ---------------------------------------------------------------------------
# POINT D'ENTRÉE
# ---------------------------------------------------------------------------


def _execute_orch(args: argparse.Namespace) -> int:
    """Exécute le benchmark en mode orch."""
    specs = _load_orch_specs_or_raise(args)
    tasks = _load_tasks_or_raise(args.task, args.quiet)

    if not args.quiet:
        _print_orch_plan(specs, tasks, args.runs)

    cells = asyncio.run(
        run_benchmark_orch(
            orch_specs=specs,
            task_ids=[t["id"] for t in tasks],
            runs=args.runs,
            warmup=args.warmup,
            sandbox_timeout_s=args.timeout,
            verbose=not args.quiet,
        )
    )

    report_path, json_path, exit_code = _save_orch_report(cells, args)
    if exit_code:
        return exit_code

    print_summary(cells, report_path, json_path)

    has_errors = any(c.n_errors > 0 for c in cells)
    return 0 if not has_errors else 1
