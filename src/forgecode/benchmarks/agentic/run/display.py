# benchmarks/agentic/run/display.py

"""Affichage console (specs, tâches, plan, résumé)."""

from __future__ import annotations

from pathlib import Path
from typing import Optional

from forgecode.benchmarks.agentic.spec import LLMSpec


DESC_TRUNCATE = 60


def _truncate(text: str, length: int = DESC_TRUNCATE) -> str:
    text = text.replace("\n", " ").strip()
    if len(text) <= length:
        return text
    return text[: length - 1] + "…"


def print_specs(specs: list[LLMSpec]) -> None:
    """Affiche les specs disponibles."""
    print(f"📦 {len(specs)} spec(s) disponible(s) :\n")
    for spec in specs:
        model_info = spec.model_id
        if spec.model_path:
            model_info += f" ({Path(spec.model_path).name})"
        print(f"  • {spec.spec_id}")
        print(f"      backend : {spec.backend}")
        print(f"      modèle  : {model_info}")
        print(f"      device  : {spec.device}")
        print()


def print_tasks(tasks: list[dict]) -> None:
    """Affiche les tâches disponibles (ID + description tronquée)."""
    print(f"📋 {len(tasks)} tâche(s) disponible(s) :\n")
    for task in tasks:
        tid = task.get("id", "?")
        desc = _truncate(task.get("description", ""))
        print(f"  • {tid:<12} {desc}")
    print()


def print_plan(specs: list[LLMSpec], tasks: list[dict], runs: int) -> None:
    """Affiche le plan avant exécution."""
    n_cells = len(specs) * len(tasks)
    n_total = n_cells * runs
    print("📋 Plan :")
    print(f"  Specs   : {len(specs)}")
    print(f"  Tâches  : {len(tasks)}")
    print(f"  Runs    : {runs} par cellule")
    print(f"  Cellules: {n_cells}")
    print(f"  Workflows totaux : {n_total}")
    print()
    for spec in specs:
        print(f"  🔧 {spec.spec_id} ({spec.backend}/{spec.device})")
    print()


def print_summary(
    cells: list,
    report_path: Optional[Path],
    json_path: Optional[Path],
) -> None:
    """Affiche le résumé final (alertes + chemins)."""
    from forgecode.benchmarks.agentic.report import compute_alerts

    alerts = compute_alerts(cells)
    warnings = [a for a in alerts if a.level == "warn"]

    print(f"\n✅ Benchmark terminé : {len(cells)} cellule(s)")
    if warnings:
        print(f"⚠️  {len(warnings)} alerte(s) :")
        for w in warnings:
            print(f"    - {w.label} : {w.detail}")
    else:
        print("🎉 Aucune alerte")

    if report_path:
        print(f"\n📄 Rapport : {report_path}")
    if json_path:
        print(f"📦 Archive : {json_path}")
