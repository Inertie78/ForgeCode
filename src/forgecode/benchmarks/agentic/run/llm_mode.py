# benchmarks/agentic/run/llm_mode.py

"""Exécution du benchmark en mode llm / llm-prod."""

from __future__ import annotations

import argparse
import asyncio
from pathlib import Path
from typing import Optional

from forgecode.benchmarks.agentic.harness import run_benchmark_agentic
from forgecode.benchmarks.agentic.prompt_sources import PromptSource
from forgecode.benchmarks.agentic.report import save_report

from .display import print_plan, print_summary
from .loader import (
    _filter_specs,
    _load_specs_or_raise,
    _load_tasks_or_raise,
)


def _execute(
    args: argparse.Namespace,
    *,
    prompt_source: Optional[PromptSource] = None,
) -> int:
    """
    Exécute le benchmark (hors modes spéciaux).

    Lève CLIError si les arguments sont invalides ou les filtres inconnus.
    """
    specs = _load_specs_or_raise(args.specs_file, args.quiet)
    specs = _filter_specs(specs, args.spec, args.quiet)
    tasks = _load_tasks_or_raise(args.task, args.quiet)

    if not args.quiet:
        print_plan(specs, tasks, args.runs)

    cells = asyncio.run(
        run_benchmark_agentic(
            specs=specs,
            task_ids=[t["id"] for t in tasks],
            runs=args.runs,
            warmup=args.warmup,
            max_debug_attempts=args.max_debug,
            sandbox_timeout_s=args.timeout,
            verbose=not args.quiet,
            prompt_source=prompt_source,
        )
    )

    report_path: Optional[Path] = None
    json_path: Optional[Path] = None

    if not args.no_save:
        report_path, json_path = save_report(
            cells,
            runs=args.runs,
            warmup=args.warmup,
            specs=specs,
        )

    print_summary(cells, report_path, json_path)

    has_errors = any(c.n_errors > 0 for c in cells)
    return 0 if not has_errors else 1
