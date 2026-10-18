# benchmarks/context_ranking/run.py

"""CLI entry point for the ranking benchmark.

Usage::

    python -m forgecode.benchmarks.context_ranking.run \\
        --dataset src/forgecode/benchmarks/context_ranking/datasets/forgecode_queries.json \\
        --strategies lexical,bm25,sbert,hybrid \\
        --output /tmp/ranking_report.md

Or via the `forge` script (registered in pyproject.toml as
`forge context-rank`).
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from forgecode.benchmarks.context_ranking.loader import (
    DatasetError,
    load_dataset,
)
from forgecode.benchmarks.context_ranking.ranker import build_full_report
from forgecode.benchmarks.context_ranking.report import write_report

_DEFAULT_DATASET = (
    "src/forgecode/benchmarks/context_ranking/datasets/"
    "forgecode_queries.json"
)
_ALL_STRATEGIES = ("lexical", "bm25", "sbert", "hybrid")


def build_parser() -> argparse.ArgumentParser:
    """Build the CLI argument parser (exposed for tests)."""
    parser = argparse.ArgumentParser(
        prog="forge context-rank",
        description="Run the file-ranking benchmark on ForgeCode.",
    )
    parser.add_argument(
        "--dataset",
        default=_DEFAULT_DATASET,
        help=f"Path to the dataset JSON (default: {_DEFAULT_DATASET})",
    )
    parser.add_argument(
        "--strategies",
        default=",".join(_ALL_STRATEGIES),
        help=(
            "Comma-separated list of strategies to evaluate "
            f"(default: {','.join(_ALL_STRATEGIES)})"
        ),
    )
    parser.add_argument(
        "--output",
        default=None,
        help=(
            "Output file path. Format is inferred from the extension "
            "(.json → JSON, otherwise Markdown). If omitted, prints to stdout."
        ),
    )
    parser.add_argument(
        "--format",
        choices=("markdown", "json"),
        default=None,
        help="Output format. Overrides the --output extension.",
    )
    parser.add_argument(
        "--top-k",
        type=int,
        default=10,
        help="Number of results to keep per query (default: 10, min: 10)",
    )
    return parser


def _parse_strategies(raw: str) -> list[str]:
    """Split and validate the --strategies value."""
    parts = [s.strip() for s in raw.split(",") if s.strip()]
    if not parts:
        raise ValueError("--strategies must contain at least one strategy")
    unknown = [s for s in parts if s not in _ALL_STRATEGIES]
    if unknown:
        raise ValueError(
            f"Unknown strategy(ies): {unknown}. "
            f"Valid: {list(_ALL_STRATEGIES)}"
        )
    return parts


def _infer_format(output: str | None, explicit: str | None) -> str:
    """Determine the output format from --format or --output extension."""
    if explicit:
        return explicit
    if output and Path(output).suffix.lower() == ".json":
        return "json"
    return "markdown"


def main(argv: list[str] | None = None) -> int:
    """Run the CLI. Returns a process exit code."""
    parser = build_parser()
    args = parser.parse_args(argv)

    try:
        strategies = _parse_strategies(args.strategies)
    except ValueError as exc:
        parser.error(str(exc))
        return 2  # unreachable, parser.error exits

    try:
        dataset = load_dataset(args.dataset)
    except DatasetError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1

    try:
        report = build_full_report(
            dataset, strategies=strategies, top_k=args.top_k,
        )
    except ValueError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1

    fmt = _infer_format(args.output, args.format)

    if args.output:
        try:
            written = write_report(report, args.output, fmt=fmt)
        except OSError as exc:
            print(f"error: cannot write report: {exc}", file=sys.stderr)
            return 1
        print(f"Report written to {written} ({fmt})")
    else:
        # stdout
        from forgecode.benchmarks.context_ranking.report import (
            render_json,
            render_markdown,
        )

        if fmt == "json":
            sys.stdout.write(render_json(report))
        else:
            sys.stdout.write(render_markdown(report))

    return 0


if __name__ == "__main__":
    sys.exit(main())
