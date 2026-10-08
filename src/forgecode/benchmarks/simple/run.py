# src/forgecode/benchmarks/simple/run.py

"""
CLI du harnais de benchmark ForgeCode.

Usage :
    python -m forgecode.benchmarks.simple.run                     # benchmark complet
    python -m forgecode.benchmarks.simple.run --tasks plan code   # tâches spécifiques
    python -m forgecode.benchmarks.simple.run --runs 3            # 3 runs par cellule
    python -m forgecode.benchmarks.simple.run --backends ollama   # Ollama seulement
    python -m forgecode.benchmarks.simple.run --gpu-variants 0 20 # llama.cpp : 2 variantes
    python -m forgecode.benchmarks.simple.run --output report.md  # chemin du rapport

Options :
    --tasks           ids des tâches (défaut : toutes)
    --runs            runs mesurés par cellule (défaut : 5)
    --warmup          warmups jetés par cellule (défaut : 1)
    --threshold       seuil de score pour "passed" (défaut : 0.7)
    --backends        backends à tester (défaut : ollama llama_cpp)
    --gpu-variants    n_gpu_layers pour llama.cpp (défaut : 0 20 -1)
    --output          chemin du rapport markdown (défaut : simple/report.md)
    --runs-dir        dossier des archives JSON (défaut : simple/runs/)
    --no-save         ne pas écrire de rapport ni d'archive

Design :
    - argparse pur, pas de dépendance externe
    - exit code 0 si tout va bien, 1 si aucune cellule valide
    - affiche la progression sur stdout
    - écrit le rapport markdown + l'archive JSON à la fin
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import Optional

from forgecode.benchmarks.simple.harness import run_benchmark_sync
from forgecode.benchmarks.simple.report import (
    DEFAULT_REPORT_PATH,
    RUNS_DIR,
    write as write_report,
    write_runs,
)
from forgecode.benchmarks.simple.tasks import load_tasks


# ---------------------------------------------------------------------------
# ARGPARSE
# ---------------------------------------------------------------------------


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="forgecode.benchmarks.simple.run",
        description="Benchmark Ollama vs llama.cpp pour ForgeCode.",
    )

    parser.add_argument(
        "--tasks",
        nargs="*",
        default=None,
        help="Ids des tâches à exécuter (défaut : toutes).",
    )
    parser.add_argument(
        "--runs",
        type=int,
        default=5,
        help="Nombre de runs mesurés par cellule (défaut : 5).",
    )
    parser.add_argument(
        "--warmup",
        type=int,
        default=1,
        help="Nombre de warmups jetés par cellule (défaut : 1).",
    )
    parser.add_argument(
        "--threshold",
        type=float,
        default=0.7,
        help="Seuil de score pour 'passed' (défaut : 0.7).",
    )
    parser.add_argument(
        "--backends",
        nargs="*",
        default=None,
        choices=["ollama", "llama_cpp"],
        help="Backends à tester (défaut : ollama llama_cpp).",
    )
    parser.add_argument(
        "--gpu-variants",
        nargs="*",
        type=int,
        default=None,
        help="Variantes n_gpu_layers pour llama.cpp (défaut : 0 20 -1).",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=DEFAULT_REPORT_PATH,
        help=f"Chemin du rapport markdown (défaut : {DEFAULT_REPORT_PATH.name}).",
    )
    parser.add_argument(
        "--runs-dir",
        type=Path,
        default=RUNS_DIR,
        help=f"Dossier des archives JSON (défaut : {RUNS_DIR.name}/).",
    )
    parser.add_argument(
        "--no-save",
        action="store_true",
        help="Ne pas écrire de rapport ni d'archive JSON.",
    )

    return parser


# ---------------------------------------------------------------------------
# VALIDATION
# ---------------------------------------------------------------------------


def _validate_args(args: argparse.Namespace) -> None:
    """Valide les arguments avant exécution."""
    if args.runs <= 0:
        raise SystemExit("❌ --runs doit être > 0")

    if args.warmup < 0:
        raise SystemExit("❌ --warmup doit être >= 0")

    if not 0.0 <= args.threshold <= 1.0:
        raise SystemExit("❌ --threshold doit être dans [0.0, 1.0]")

    if args.tasks:
        available = {t["id"] for t in load_tasks()}
        unknown = set(args.tasks) - available
        if unknown:
            raise SystemExit(
                f"❌ Tâches inconnues : {sorted(unknown)}. "
                f"Disponibles : {sorted(available)}"
            )


# ---------------------------------------------------------------------------
# AFFICHAGE
# ---------------------------------------------------------------------------


def _print_banner(args: argparse.Namespace) -> None:
    """Affiche la configuration du benchmark."""
    print("=" * 72)
    print("🎯 Benchmark ForgeCode — Ollama vs llama.cpp")
    print("=" * 72)
    print(f"  Tâches       : {args.tasks or 'toutes'}")
    print(f"  Runs         : {args.runs}")
    print(f"  Warmup       : {args.warmup}")
    print(f"  Seuil        : {args.threshold}")
    print(f"  Backends     : {args.backends or ['ollama', 'llama_cpp']}")
    print(f"  GPU variants : {args.gpu_variants or [0, 20, -1]}")
    print(f"  Sortie       : {args.output}")
    print(f"  Archive      : {args.runs_dir}")
    print("=" * 72)
    print()


def _print_cell_summary(cells: list) -> None:
    """Affiche un résumé compact des cellules."""
    print()
    print("=" * 72)
    print("📊 Résumé")
    print("=" * 72)

    for cell in cells:
        gpu = "—" if cell.n_gpu_layers is None else str(cell.n_gpu_layers)
        status = "✅" if cell.n_errors == 0 else "⚠️"
        print(
            f"{status} {cell.task_id:8s} | "
            f"{cell.backend:10s} | "
            f"gpu={gpu:>3s} | "
            f"dev={cell.device:5s} | "
            f"lat={cell.latency_mean_s:6.3f}s | "
            f"tok/s={cell.tokens_per_s_mean:6.2f} | "
            f"score={cell.score_mean:.3f} | "
            f"pass={cell.pass_rate * 100:3.0f}% | "
            f"err={cell.n_errors}"
        )

    print("=" * 72)


# ---------------------------------------------------------------------------
# ÉCRITURE DES RAPPORTS
# ---------------------------------------------------------------------------


def _write_reports(
    cells: list,
    args: argparse.Namespace,
) -> tuple[Optional[Path], Optional[Path]]:
    """
    Écrit le rapport markdown et l'archive JSON.

    Returns:
        (markdown_path, json_path) — None si échec ou --no-save.
    """
    if args.no_save:
        return None, None

    md_path: Optional[Path] = None
    json_path: Optional[Path] = None

    # Rapport markdown
    try:
        md_path = write_report(
            cells,
            output_path=args.output,
            runs=args.runs,
            warmup=args.warmup,
        )
        print(f"\n📝 Rapport écrit : {md_path}")
    except Exception as exc:
        print(
            f"\n⚠️ Impossible d'écrire le rapport : {exc}",
            file=sys.stderr,
        )

    # Archive JSON (pour le ranking)
    try:
        json_path = write_runs(
            cells,
            runs_dir=args.runs_dir,
            runs=args.runs,
            warmup=args.warmup,
        )
        print(f"📦 Archive JSON : {json_path}")
    except Exception as exc:
        print(
            f"\n⚠️ Impossible d'écrire l'archive JSON : {exc}",
            file=sys.stderr,
        )

    return md_path, json_path


# ---------------------------------------------------------------------------
# MAIN
# ---------------------------------------------------------------------------


def main(argv: list[str] | None = None) -> int:
    """
    Point d'entrée CLI.

    Retourne un exit code :
        0 → au moins une cellule valide
        1 → aucune cellule valide (tout a échoué)
    """
    parser = _build_parser()
    args = parser.parse_args(argv)

    _validate_args(args)
    _print_banner(args)

    # Exécution
    try:
        cells = run_benchmark_sync(
            task_ids=args.tasks,
            runs=args.runs,
            warmup=args.warmup,
            threshold=args.threshold,
            backends=args.backends,
            gpu_variants=args.gpu_variants,
        )
    except KeyboardInterrupt:
        print("\n⚠️ Interrompu par l'utilisateur.", file=sys.stderr)
        return 1
    except Exception as exc:
        print(f"\n❌ Erreur pendant le benchmark : {exc}", file=sys.stderr)
        return 1

    if not cells:
        print("❌ Aucune cellule produite.", file=sys.stderr)
        return 1

    # Résumé
    _print_cell_summary(cells)

    # Rapports (markdown + JSON)
    _write_reports(cells, args)

    # Exit code
    valid = [c for c in cells if c.n_errors == 0]
    return 0 if valid else 1


if __name__ == "__main__":
    sys.exit(main())
