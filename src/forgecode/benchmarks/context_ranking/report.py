# benchmarks/context_ranking/report.py

"""Rendering of ranking benchmark results.

Takes the dict returned by `ranker.build_full_report()` and renders it
as either Markdown (human-readable) or JSON (machine-readable).

The report is intentionally dependency-free (no `tabulate`, no `rich`):
we format Markdown tables by hand to keep the import graph small and
avoid pulling a CLI dependency into the benchmark module.
"""

from __future__ import annotations

import json
from pathlib import Path

# Strategy display order — used in Markdown tables.
_STRATEGY_ORDER = ("lexical", "bm25", "sbert", "hybrid")
_METRIC_KEYS = ("hit@1", "hit@3", "hit@5", "mrr", "ndcg@10")


def render_markdown(report: dict) -> str:
    """Render a `build_full_report()` dict as Markdown.

    Args:
        report: dict with keys dataset, root, n_queries, strategies.

    Returns:
        A Markdown string ending with a newline.
    """
    dataset = report.get("dataset", "?")
    root = report.get("root", "?")
    n_queries = report.get("n_queries", 0)
    top_k = report.get("top_k")
    strategies: dict = report.get("strategies", {})

    lines: list[str] = []
    lines.append(f"# Ranking benchmark: `{dataset}`")
    lines.append("")
    lines.append(f"- **Root**: `{root}`")
    lines.append(f"- **Queries**: {n_queries}")
    if top_k is not None:
        lines.append(f"- **Top-k**: {top_k}")
    lines.append("")

    if not strategies:
        lines.append("_No strategies were evaluated._")
        lines.append("")
        return "\n".join(lines)

    # Sort strategies: known order first, unknown appended alphabetically.
    ordered = [s for s in _STRATEGY_ORDER if s in strategies]
    ordered += sorted(s for s in strategies if s not in _STRATEGY_ORDER)

    # Header row
    header = "| Strategy | " + " | ".join(_METRIC_KEYS) + " |"
    sep = "|" + "---|" * (len(_METRIC_KEYS) + 1)
    lines.append(header)
    lines.append(sep)

    # Body rows
    for name in ordered:
        metrics = strategies[name]
        cells = [_fmt_metric(metrics.get(k)) for k in _METRIC_KEYS]
        lines.append(f"| `{name}` | " + " | ".join(cells) + " |")

    lines.append("")
    return "\n".join(lines)


def render_json(report: dict) -> str:
    """Render a `build_full_report()` dict as pretty JSON."""
    return json.dumps(report, indent=2, sort_keys=True) + "\n"


def write_report(
    report: dict,
    path: str | Path,
    fmt: str = "markdown",
) -> Path:
    """Write `report` to `path` in the requested format.

    Args:
        report: dict from `build_full_report()`.
        path: destination file path.
        fmt: "markdown" (or "md") or "json".

    Returns:
        The path that was written.

    Raises:
        ValueError: if `fmt` is unknown.
    """
    fmt_norm = fmt.lower()
    if fmt_norm in ("markdown", "md"):
        content = render_markdown(report)
    elif fmt_norm == "json":
        content = render_json(report)
    else:
        raise ValueError(
            f"Unknown report format: {fmt!r} (expected 'markdown' or 'json')"
        )

    out = Path(path)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(content, encoding="utf-8")
    return out


def _fmt_metric(value: object) -> str:
    """Format a metric value for a Markdown cell."""
    if isinstance(value, (int, float)):
        return f"{float(value):.3f}"
    return "—"


__all__ = [
    "render_markdown",
    "render_json",
    "write_report",
]
