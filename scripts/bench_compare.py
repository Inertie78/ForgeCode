#!/usr/bin/env python3
"""
Comparaison des runs de benchmark ForgeCode.

Usage:
    make bench-report
    OU
    python3 scripts/bench_compare.py [--last N] [--only 7b,14b]
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path


RUNS_DIR = Path("src/forgecode/benchmarks/agentic/runs")


def parse_args() -> argparse.Namespace:
    """Parse les arguments CLI."""
    parser = argparse.ArgumentParser(
        description="Compare les runs de benchmark ForgeCode.",
    )
    parser.add_argument(
        "--last",
        type=int,
        default=65,
        help="Nombre de runs à considérer (défaut: 65 = 5 configs × 13 tâches)",
    )
    parser.add_argument(
        "--only",
        type=str,
        default="",
        help="Filtrer les modèles (ex: '7b,14b' ou '7b,14b,32b')",
    )
    return parser.parse_args()


def load_runs(last: int) -> list[tuple[Path, dict]]:
    """Charge les N derniers runs JSON (hors symlink current.json)."""
    if not RUNS_DIR.exists():
        print(f"❌ Répertoire introuvable : {RUNS_DIR}")
        return []

    runs = sorted(
        RUNS_DIR.glob("*.json"),
        key=lambda p: p.stat().st_mtime,
        reverse=True,
    )

    result: list[tuple[Path, dict]] = []
    for run_file in runs:
        # Ignorer le symlink current.json
        if run_file.name == "current.json":
            continue

        try:
            data = json.loads(run_file.read_text())
            result.append((run_file, data))
        except (OSError, json.JSONDecodeError):
            continue

        if len(result) >= last:
            break

    return result


def discover_models(runs: list[tuple[Path, dict]]) -> list[str]:
    """Découvre les modèles à partir des spec_id des runs.

    Returns:
        Liste triée des modèles (ex: ['7b', '14b', '32b', 'qwen3_27b', 'qwen3_30b']).
        L'ordre est déterministe : alphabétique.
    """
    models: set[str] = set()
    for _, data in runs:
        for cell in data.get("cells", []):
            spec = cell.get("spec_id", "")
            model = spec.replace("orch::models_", "").replace(".json", "")
            if model:
                models.add(model)
    return sorted(models)


def build_table(
    runs: list[tuple[Path, dict]],
    models_filter: set[str],
) -> dict[str, dict[str, dict]]:
    """Construit le tableau {task: {model: {score, external, power_wh}}}."""
    table: dict[str, dict[str, dict]] = {}
    for _, data in runs:
        cells = data.get("cells", [])
        if not cells:
            continue
        cell = cells[0]
        spec = cell.get("spec_id", "")
        model = spec.replace("orch::models_", "").replace(".json", "")
        if model not in models_filter:
            continue

        run = cell.get("runs", [{}])[0]
        coder = next(
            (
                d
                for d in run.get("score", {}).get("details", [])
                if d.get("step_name") == "coder"
            ),
            {},
        )
        table.setdefault(cell["task_id"], {})[model] = {
            "score": cell.get("score_mean", 0.0),
            "external": coder.get("external_passed"),
            "power_wh": cell.get("total_power_mean_wh", 0.0),
        }
    return table


def format_cell(entry: dict | None) -> str:
    """Formate une cellule du tableau."""
    if entry is None:
        return "  ?  "
    score = entry["score"]
    ext = entry["external"]
    icon = "✅" if ext is True else ("❌" if ext is False else "·")
    return f"{icon} {score:.3f}"


def print_table(table: dict, models: list[str]) -> None:
    """Affiche le tableau comparatif."""
    if not table:
        print("❌ Aucun run trouvé.")
        return

    # Largeur de la colonne modèle (8 = "qwen3_27b")
    model_width = max(8, max((len(m) for m in models), default=8))

    header = f"{'Task':<35} |" + "|".join(
        f" {m:>{model_width}} " for m in models
    )
    print(header)
    print("─" * len(header))

    for task in sorted(table.keys()):
        row = table[task]
        cells = [format_cell(row.get(m)) for m in models]
        print(f"{task:<35} |" + "|".join(
            f" {c:>{model_width}} " for c in cells
        ))

    # Stats
    print("─" * len(header))
    for m in models:
        scores = [
            table[t][m]["score"]
            for t in table
            if m in table[t]
        ]
        passed = sum(
            1
            for t in table
            if m in table[t] and table[t][m]["external"] is True
        )
        total = len(scores)
        if total:
            avg = sum(scores) / total
            powers = [
                table[t][m].get("power_wh", 0.0)
                for t in table
                if m in table[t] and table[t][m].get("power_wh")
            ]
            power_total = sum(powers)
            power_str = (
                f" | énergie = {power_total:.3f} Wh"
                if powers
                else ""
            )
            print(
                f"  {m:>{model_width}} : moyenne = {avg:.3f} | "
                f"external pass = {passed}/{total}{power_str}"
            )


def main() -> None:
    """Point d'entrée."""
    args = parse_args()

    print(f"📊 Chargement des {args.last} derniers runs...")
    runs = load_runs(args.last)
    print(f"   {len(runs)} runs chargés")

    # Découverte dynamique des modèles
    all_models = discover_models(runs)
    print(f"   Modèles détectés : {', '.join(all_models)}")

    # Filtrage si --only
    if args.only:
        models = [m.strip() for m in args.only.split(",")]
    else:
        models = all_models

    print()

    table = build_table(runs, set(models))
    print_table(table, models)


if __name__ == "__main__":
    main()
