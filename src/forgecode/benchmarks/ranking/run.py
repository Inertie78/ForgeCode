# benchmarks/ranking/run.py

"""
CLI du classement pondéré.

Charge les résultats de benchmarks (agentic + simple), les classe
par profil, et produit le rapport markdown + JSON.

Responsabilités :
    - parser les arguments
    - charger les cellules (loader.py)
    - appeler save_report
    - afficher un résumé final

Ne fait pas :
    - charger les JSON (voir loader.py)
    - classer (voir ranker.py)
    - rendre (voir report.py)

Design :
    - main() retourne TOUJOURS un int
    - défaut bavard, -q/--quiet pour scripting
    - --list-profiles pour découvrir les profils
    - erreur claire si aucune donnée à classer

Usage :
    python -m benchmarks.ranking.run --list-profiles
    python -m benchmarks.ranking.run
    python -m benchmarks.ranking.run --profile speed
    python -m benchmarks.ranking.run -q --no-save
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import Optional, Sequence

from forgecode.benchmarks.ranking.loader import (
    AGENTIC_RUNS_DIR,
    SIMPLE_RUNS_DIR,
    load_all_cells,
)
from forgecode.benchmarks.ranking.ranker import (
    PROFILE_LABELS,
    Recommendation,
    rank,
    recommend,
)
from forgecode.benchmarks.ranking.report import (
    REPORT_PATH,
    RUNS_DIR,
    save_report,
)
from forgecode.benchmarks.ranking.weights import (
    DEFAULT_PROFILE,
    list_profiles,
)

# ---------------------------------------------------------------------------
# HELPERS DE main
# ---------------------------------------------------------------------------


def _load_cells_or_fail(
    agentic_dir: Path,
    simple_dir: Path,
    quiet: bool,
) -> Optional[list]:
    """
    Charge les cellules, retourne None si aucune donnée (message déjà print).
    """
    if not quiet:
        print("📂 Chargement des runs…")

    cells = load_all_cells(
        agentic_runs_dir=agentic_dir,
        simple_runs_dir=simple_dir,
    )

    if not cells:
        print(
            "❌ Aucune donnée à classer. "
            "Lance d'abord un benchmark (agentic ou simple).",
            file=sys.stderr,
        )
        return None

    return cells


def _print_ranking(ranked: list, profile: str, quiet: bool) -> None:
    """Affiche le classement ligne à ligne (no-op si quiet)."""
    if quiet:
        return
    print(f"🏅 Classement ({profile}) :")
    for r in ranked:
        print(
            f"  {r.rank}. {r.spec_id:<40} "
            f"composite = {r.composite:.3f}"
        )
    print()


def _save_report_safe(
    cells: list,
    args: argparse.Namespace,
) -> tuple[Optional[Path], Optional[Path], int]:
    """
    Sauvegarde le rapport si demandé.

    Returns:
        (report_path, json_path, exit_code) — exit_code != 0 si échec.
    """
    if args.no_save:
        return None, None, 0

    target_report: Path = args.report_path or REPORT_PATH
    target_runs_dir: Path = args.runs_dir or RUNS_DIR

    try:
        report_path, json_path = save_report(
            cells,
            profile=args.profile,
            report_path=target_report,
            runs_dir=target_runs_dir,
        )
    except OSError as exc:
        print(f"❌ Écriture impossible : {exc}", file=sys.stderr)
        return None, None, 1

    return report_path, json_path, 0

# ---------------------------------------------------------------------------
# AFFICHAGE
# ---------------------------------------------------------------------------


def print_profiles() -> None:
    """Affiche les profils disponibles."""
    print(f"📊 {len(list_profiles())} profil(s) disponible(s) :\n")
    for prof in list_profiles():
        label = PROFILE_LABELS.get(prof, prof)
        marker = " (défaut)" if prof == DEFAULT_PROFILE else ""
        print(f"  • {prof}{marker}")
        print(f"      {label}")
    print()


def print_plan(
    n_cells: int,
    profile: str,
    agentic_dir: Path,
    simple_dir: Path,
    quiet: bool,
) -> None:
    """Affiche le plan avant exécution."""
    if quiet:
        return
    print("📋 Plan :")
    print(f"  Cellules à classer : {n_cells}")
    print(f"  Profil principal   : {profile}")
    print(f"  Source agentique   : {agentic_dir}")
    print(f"  Source simple      : {simple_dir}")
    print()


def print_summary(
    recommendations: list[Recommendation],
    report_path: Optional[Path],
    json_path: Optional[Path],
) -> None:
    """Affiche le résumé final."""
    print("\n✅ Classement terminé")
    if recommendations:
        print(f"🏆 {len(recommendations)} recommandation(s) :")
        for rec in recommendations:
            print(f"    • {rec.label:<20} → {rec.spec_id} "
                  f"(composite {rec.composite:.3f})")
    if report_path:
        print(f"\n📄 Rapport : {report_path}")
    if json_path:
        print(f"📦 Archive : {json_path}")


# ---------------------------------------------------------------------------
# PARSING
# ---------------------------------------------------------------------------


def build_parser() -> argparse.ArgumentParser:
    """Construit le parser argparse."""
    parser = argparse.ArgumentParser(
        prog="python -m benchmarks.ranking.run",
        description="Classement pondéré ForgeCode (multi-profils).",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=(
            "Exemples :\n"
            "  # Lister les profils\n"
            "  python -m benchmarks.ranking.run --list-profiles\n"
            "\n"
            "  # Classement par défaut (quality)\n"
            "  python -m benchmarks.ranking.run\n"
            "\n"
            "  # Classement par vitesse\n"
            "  python -m benchmarks.ranking.run --profile speed\n"
        ),
    )

    parser.add_argument(
        "--profile",
        default=DEFAULT_PROFILE,
        metavar="NAME",
        help=f"Profil principal (défaut : {DEFAULT_PROFILE})",
    )
    parser.add_argument(
        "--agentic-runs",
        type=Path,
        default=None,
        metavar="DIR",
        help=f"Dossier des runs agentiques (défaut : {AGENTIC_RUNS_DIR.name}/)",
    )
    parser.add_argument(
        "--simple-runs",
        type=Path,
        default=None,
        metavar="DIR",
        help=f"Dossier des runs simples (défaut : {SIMPLE_RUNS_DIR.name}/)",
    )
    parser.add_argument(
        "--report-path",
        type=Path,
        default=None,
        metavar="PATH",
        help=f"Chemin du rapport markdown (défaut : {REPORT_PATH.name})",
    )
    parser.add_argument(
        "--runs-dir",
        type=Path,
        default=None,
        metavar="DIR",
        help="Dossier d'archivage JSON (défaut : runs/)",
    )
    parser.add_argument(
        "--no-save",
        action="store_true",
        help="Ne pas écrire de rapport",
    )
    parser.add_argument(
        "--list-profiles",
        action="store_true",
        help="Lister les profils et quitter",
    )
    parser.add_argument(
        "-q",
        "--quiet",
        action="store_true",
        help="Supprimer la progression",
    )

    return parser


# ---------------------------------------------------------------------------
# MAIN
# ---------------------------------------------------------------------------


def _validate_profile(profile: str) -> None:
    """Lève ValueError si le profil est inconnu."""
    if profile not in list_profiles():
        available = ", ".join(list_profiles())
        raise ValueError(
            f"Profil inconnu : '{profile}'. Disponibles : {available}"
        )

def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.list_profiles:
        print_profiles()
        return 0

    try:
        _validate_profile(args.profile)
    except ValueError as exc:
        print(f"❌ {exc}", file=sys.stderr)
        return 1

    agentic_dir = args.agentic_runs or AGENTIC_RUNS_DIR
    simple_dir = args.simple_runs or SIMPLE_RUNS_DIR

    cells = _load_cells_or_fail(agentic_dir, simple_dir, args.quiet)
    if cells is None:
        return 1

    print_plan(len(cells), args.profile, agentic_dir, simple_dir, args.quiet)

    ranked = rank(cells, profile=args.profile)
    recommendations = recommend(cells)

    _print_ranking(ranked, args.profile, args.quiet)

    report_path, json_path, exit_code = _save_report_safe(cells, args)
    if exit_code:
        return exit_code

    print_summary(recommendations, report_path, json_path)
    return 0

if __name__ == "__main__":
    sys.exit(main())


__all__ = [
    "main",
    "build_parser",
    "print_profiles",
    "print_plan",
    "print_summary",
]
