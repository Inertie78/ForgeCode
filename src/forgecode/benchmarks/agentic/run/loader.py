# benchmarks/agentic/run/loader.py

"""Chargement et filtrage des specs/tâches + modes listing."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import Optional

from forgecode.benchmarks.agentic.spec import (
    LLMSpec,
    find_spec,
    load_specs,
)
from forgecode.benchmarks.agentic.tasks import load_task, load_tasks

from .display import print_specs, print_tasks
from .errors import CLIError


def _load_specs_or_raise(
    specs_file: Optional[Path], quiet: bool
) -> list[LLMSpec]:
    """Charge les specs ou lève CLIError."""
    try:
        specs = load_specs(specs_file)
    except FileNotFoundError as exc:
        raise CLIError(f"Fichier de specs introuvable : {exc}") from exc
    except ValueError as exc:
        raise CLIError(f"Fichier de specs invalide : {exc}") from exc

    if not specs:
        raise CLIError("Aucune spec dans le fichier")

    if not quiet:
        print(f"📦 {len(specs)} spec(s) chargée(s)\n")

    return specs


def _filter_specs(
    specs: list[LLMSpec],
    spec_id: Optional[str],
    quiet: bool,
) -> list[LLMSpec]:
    """Filtre les specs si --spec est fourni. Lève CLIError si inconnu."""
    if not spec_id:
        return specs

    try:
        return [find_spec(specs, spec_id)]
    except ValueError as exc:
        raise CLIError(str(exc)) from exc


def _load_tasks_or_raise(
    task_id: Optional[str],
    quiet: bool,
) -> list[dict]:
    """Charge les tâches ou lève CLIError."""
    if task_id:
        try:
            tasks = [load_task(task_id)]
        except (FileNotFoundError, ValueError, KeyError) as exc:
            raise CLIError(
                f"Tâche '{task_id}' introuvable : {exc}"
            ) from exc
    else:
        try:
            tasks = load_tasks()
        except Exception as exc:  # noqa: BLE001
            raise CLIError(
                f"Chargement des tâches impossible : {exc}"
            ) from exc

    if not tasks:
        raise CLIError("Aucune tâche disponible")

    if not quiet:
        print(f"📋 {len(tasks)} tâche(s) chargée(s)\n")

    return tasks


# ---------------------------------------------------------------------------
# MODES LISTING
# ---------------------------------------------------------------------------


def _run_list_specs(args: argparse.Namespace) -> int:
    """Mode --list-specs. Retourne le code de sortie."""
    try:
        specs = load_specs(args.specs_file)
    except (FileNotFoundError, ValueError) as exc:
        print(f"❌ {exc}", file=sys.stderr)
        return 1
    print_specs(specs)
    return 0


def _run_list_tasks(args: argparse.Namespace) -> int:
    """Mode --list-tasks. Retourne le code de sortie."""
    try:
        tasks = load_tasks()
    except Exception as exc:  # noqa: BLE001
        print(f"❌ {exc}", file=sys.stderr)
        return 1
    print_tasks(tasks)
    return 0
