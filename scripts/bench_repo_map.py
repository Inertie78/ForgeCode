#!/usr/bin/env python3
"""Benchmark offline de la Repo Map (multi-budgets).

Mesure, sans LLM ni réseau :
- temps de build (ms)
- occupation du budget tokens
- fichiers inclus / total
- recouvrement avec les fichiers chauds (git log)
- recouvrement avec les hubs (top 20 PageRank)
- nombre de hot files dans le top 20% PageRank
- nombre de symboles rendus

Sortie : tableau Markdown (stdout).

Usage :
    python scripts/bench_repo_map.py [ROOT]
    python scripts/bench_repo_map.py --budgets 500,1000,2000,4000
    python scripts/bench_repo_map.py --hot-commits 20
"""

from __future__ import annotations

import argparse
import subprocess
import sys
import time
from pathlib import Path

from forgecode.core.context.file_scanner import IGNORE_DIRS
from forgecode.core.repo_map import RepoMapBuilder


DEFAULT_BUDGETS = [500, 1000, 2000, 4000]
DEFAULT_HOT_COMMITS = 10


def _hot_files(root: Path, n_commits: int) -> set[str]:
    """Fichiers modifiés dans les ``n_commits`` derniers commits Git.

    Filtre les chemins exclus par ``FileScanner`` (tests, fixtures,
    build, etc.) pour que l'overlap mesure quelque chose de pertinent.
    """
    try:
        out = subprocess.check_output(
            ["git", "log", f"-{n_commits}", "--name-only", "--pretty=format:"],
            cwd=str(root),
            stderr=subprocess.DEVNULL,
            text=True,
        )
    except (subprocess.CalledProcessError, FileNotFoundError):
        return set()

    hot: set[str] = set()
    for line in out.splitlines():
        path = line.strip()
        if not path:
            continue
        parts = path.split("/")
        if any(p in IGNORE_DIRS for p in parts):
            continue
        hot.add(path)
    return hot


def _bench(root: Path, budget: int, hot: set[str]) -> dict:
    """Build la Repo Map et retourne les métriques."""
    t0 = time.perf_counter()
    repo_map = RepoMapBuilder(str(root), budget_tokens=budget).build()
    elapsed_ms = (time.perf_counter() - t0) * 1000

    included = set(repo_map.files_included)
    scores = repo_map.pagerank_scores  # tuple[(path, score)] trié (path asc)
    total = len(scores)

    # Hot overlap (fichiers récents dans la Repo Map)
    overlap = (len(included & hot) / len(hot)) if hot else 0.0

    # Hub recall (top 20 PageRank dans la Repo Map)
    by_score = sorted(scores, key=lambda kv: (-kv[1], kv[0]))
    top20 = {node for node, _ in by_score[:20]}
    hub_recall = (
        len(included & top20) / len(top20) if top20 else 0.0
    )

    # Hot files dans le top 20% PageRank (rangs 1..total*0.2)
    rank_of = {
        node: i + 1 for i, (node, _) in enumerate(by_score)
    }
    cutoff = int(total * 0.2)
    hot_in_top20 = sum(
        1 for h in hot if rank_of.get(h, total + 1) <= cutoff
    )

    return {
        "budget": budget,
        "tokens_used": repo_map.tokens_used,
        "tokens_budget": repo_map.tokens_budget,
        "files_included": len(repo_map.files_included),
        "files_total": repo_map.files_total,
        "symbols": len(repo_map.symbols),
        "hot_overlap": overlap,
        "hub_recall": hub_recall,
        "hot_in_top20pct": hot_in_top20,
        "hot_total": len(hot),
        "time_ms": elapsed_ms,
    }


def _print_table(rows: list[dict]) -> None:
    """Affiche le tableau Markdown."""
    header = (
        "| Budget | Tokens | Fichiers | Symboles "
        "| Hub-recall@20 | Hot-top20% | Overlap@hot | Temps (ms) |"
    )
    sep = "|---|---|---|---|---|---|---|---|"
    print(header)
    print(sep)
    for r in rows:
        print(
            f"| {r['budget']} "
            f"| {r['tokens_used']}/{r['tokens_budget']} "
            f"| {r['files_included']}/{r['files_total']} "
            f"| {r['symbols']} "
            f"| {r['hub_recall']:.2f} "
            f"| {r['hot_in_top20pct']}/{r['hot_total']} "
            f"| {r['hot_overlap']:.2f} "
            f"| {r['time_ms']:.0f} |"
        )


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "root", nargs="?", default=".", help="Racine du projet"
    )
    parser.add_argument(
        "--budgets",
        default=",".join(map(str, DEFAULT_BUDGETS)),
        help="Budgets séparés par virgules (défaut : 500,1000,2000,4000)",
    )
    parser.add_argument(
        "--hot-commits",
        type=int,
        default=DEFAULT_HOT_COMMITS,
        help="Nombre de commits récents pour les fichiers chauds (défaut : 10)",
    )
    args = parser.parse_args()

    root = Path(args.root).resolve()
    if not root.is_dir():
        print(f"error: root not found: {root}", file=sys.stderr)
        return 1

    try:
        budgets = [int(b) for b in args.budgets.split(",")]
    except ValueError:
        print(
            f"error: invalid --budgets: {args.budgets!r}", file=sys.stderr
        )
        return 1

    hot = _hot_files(root, args.hot_commits)
    print(f"# Repo Map benchmark — {root}")
    print(f"# Hot files: {len(hot)} (derniers {args.hot_commits} commits)")
    print()

    rows = [_bench(root, b, hot) for b in budgets]
    _print_table(rows)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
