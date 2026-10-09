# benchmarks/agentic/run.py

"""
CLI du benchmark agentique.

Point d'entrée utilisateur : lance le harness, sauvegarde le rapport.

Responsabilités :
    - parser les arguments (argparse)
    - lister les specs / tâches disponibles (--list-specs, --list-tasks)
    - filtrer les specs et tâches demandées
    - appeler run_benchmark_agentic
    - sauvegarder le rapport via save_report
    - afficher un résumé final (alertes + chemins)

Ne fait pas :
    - exécuter un workflow (voir workflow_llm.py)
    - orchestrer plusieurs specs (voir harness.py)
    - rendre le rapport (voir report.py)

Design :
    - main() retourne TOUJOURS un int (code de sortie)
    - les helpers lèvent CLIError, main() la rattrape
    - pas de sys.exit() dans les helpers (testable directement)
    - défaut bavard : la progression est visible
    - -q/--quiet : supprime la progression (scripting, arrière-plan)
    - pas de --dry-run : on affiche le plan, puis Ctrl+C si besoin
    - pas d'estimation de durée (pas de données fiables en Phase 1)

Usage :
    python -m benchmarks.agentic.run --list-specs
    python -m benchmarks.agentic.run --list-tasks
    python -m benchmarks.agentic.run --spec llama3.1-8b-q4km-ollama --task fibonacci
    python -m benchmarks.agentic.run --runs 3
"""

from __future__ import annotations

import argparse
import asyncio
import sys
from pathlib import Path
from typing import Optional, Sequence

from forgecode.benchmarks.agentic.prompt_sources import (
    BenchPromptSource,
    ProdPromptSource,
    PromptSource,
)

from forgecode.benchmarks.agentic.harness import (
    DEFAULT_MAX_DEBUG_ATTEMPTS,
    DEFAULT_RUNS,
    DEFAULT_SANDBOX_TIMEOUT_S,
    DEFAULT_WARMUP,
    run_benchmark_agentic,
    run_benchmark_orch,
)
from forgecode.benchmarks.agentic.orch_spec import (
    DEFAULT_MODELS_CONFIG,
    find_orch_spec,
    load_orch_specs,
)

from forgecode.benchmarks.agentic.report import (
    save_report,
)

from forgecode.benchmarks.agentic.spec import (
    DEFAULT_SPECS_PATH,
    LLMSpec,
    find_spec,
    load_specs,
)
from forgecode.benchmarks.agentic.tasks import load_task, load_tasks



# ---------------------------------------------------------------------------
# EXCEPTION UTILISATEUR
# ---------------------------------------------------------------------------


class CLIError(Exception):
    """
    Erreur utilisateur du CLI (spec/tâche inconnue, arg invalide).

    Levée par les helpers, rattrapée par main() qui la transforme
    en code de sortie 1 + message sur stderr.
    """


# ---------------------------------------------------------------------------
# AFFICHAGE
# ---------------------------------------------------------------------------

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


# ---------------------------------------------------------------------------
# CHARGEMENT (lèvent CLIError)
# ---------------------------------------------------------------------------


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
            raise CLIError(f"Chargement des tâches impossible : {exc}") from exc

    if not tasks:
        raise CLIError("Aucune tâche disponible")

    if not quiet:
        print(f"📋 {len(tasks)} tâche(s) chargée(s)\n")

    return tasks


# ---------------------------------------------------------------------------
# PARSING
# ---------------------------------------------------------------------------


def build_parser() -> argparse.ArgumentParser:
    """Construit le parser argparse."""
    parser = argparse.ArgumentParser(
        prog="python -m benchmarks.agentic.run",
        description="Benchmark agentique ForgeCode (workflows multi-agents).",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=(
            "Exemples :\n"
            "  # Lister les specs disponibles\n"
            "  python -m benchmarks.agentic.run --list-specs\n"
            "\n"
            "  # Lister les tâches\n"
            "  python -m benchmarks.agentic.run --list-tasks\n"
            "\n"
            "  # Run ciblé sur 1 spec et 1 tâche\n"
            "  python -m benchmarks.agentic.run --spec ollama-llama3.1 "
            "--task fibonacci\n"
            "\n"
            "  # Run complet\n"
            "  python -m benchmarks.agentic.run --runs 3\n"
        ),
    )

    parser.add_argument(
        "--spec",
        metavar="SPEC_ID",
        help="Exécuter une seule spec (défaut : toutes)",
    )
    parser.add_argument(
        "--mode",
        choices=["llm", "llm-prod", "orch"],
        default="llm",
        help="Mode : llm (défaut) ou orch (via AgentOrchestrator)",
    )
    parser.add_argument(
        "--spec-orch",
        metavar="SPEC_ID",
        help="Exécuter une seule orch spec (mode orch)",
    )
    parser.add_argument(
        "--models-config",
        type=Path,
        default=None,
        metavar="PATH",
        help=f"Fichier models.json (défaut : {DEFAULT_MODELS_CONFIG})",
    )
    parser.add_argument(
        "--task",
        metavar="TASK_ID",
        help="Exécuter une seule tâche (défaut : toutes)",
    )
    parser.add_argument(
        "--specs-file",
        metavar="PATH",
        type=Path,
        default=None,
        help=f"Fichier de specs custom (défaut : {DEFAULT_SPECS_PATH.name})",
    )
    parser.add_argument(
        "--runs",
        type=int,
        default=DEFAULT_RUNS,
        help=f"Runs mesurés par cellule (défaut : {DEFAULT_RUNS})",
    )
    parser.add_argument(
        "--warmup",
        type=int,
        default=DEFAULT_WARMUP,
        help=f"Warmups jetés par cellule (défaut : {DEFAULT_WARMUP})",
    )
    parser.add_argument(
        "--max-debug",
        type=int,
        default=DEFAULT_MAX_DEBUG_ATTEMPTS,
        metavar="N",
        help=(
            f"Itérations debugger max par workflow "
            f"(défaut : {DEFAULT_MAX_DEBUG_ATTEMPTS})"
        ),
    )
    parser.add_argument(
        "--timeout",
        type=float,
        default=DEFAULT_SANDBOX_TIMEOUT_S,
        metavar="S",
        help=(
            f"Timeout sandbox par exécution en secondes "
            f"(défaut : {DEFAULT_SANDBOX_TIMEOUT_S})"
        ),
    )
    parser.add_argument(
        "--no-save",
        action="store_true",
        help="Ne pas écrire report.md ni runs/*.json",
    )
    parser.add_argument(
        "--list-specs",
        action="store_true",
        help="Lister les specs disponibles et quitter",
    )
    parser.add_argument(
        "--list-tasks",
        action="store_true",
        help="Lister les tâches disponibles et quitter",
    )
    parser.add_argument(
        "-q",
        "--quiet",
        action="store_true",
        help="Supprimer la progression (utile en arrière-plan)",
    )

    return parser


# ---------------------------------------------------------------------------
# VALIDATION
# ---------------------------------------------------------------------------


def _validate_args(args: argparse.Namespace) -> None:
    """Valide les arguments numériques. Lève CLIError si invalide."""
    if args.runs < 1:
        raise CLIError("--runs doit être >= 1")
    if args.warmup < 0:
        raise CLIError("--warmup doit être >= 0")
    if args.max_debug < 0:
        raise CLIError("--max-debug doit être >= 0")
    if args.timeout <= 0:
        raise CLIError("--timeout doit être > 0")


# ---------------------------------------------------------------------------
# MODES SPÉCIAUX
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


# ---------------------------------------------------------------------------
# MAIN
# ---------------------------------------------------------------------------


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

    # --- Affichage du plan (défaut bavard) ---
    if not args.quiet:
        print_plan(specs, tasks, args.runs)

    # --- Exécution ---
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

    # --- Sauvegarde ---
    report_path: Optional[Path] = None
    json_path: Optional[Path] = None

    if not args.no_save:
        report_path, json_path = save_report(
            cells,
            runs=args.runs,
            warmup=args.warmup,
            specs=specs,
        )

    # --- Résumé final ---
    print_summary(cells, report_path, json_path)

    # Code de sortie : 0 si tout va bien, 1 si erreurs dans les cellules
    has_errors = any(c.n_errors > 0 for c in cells)
    return 0 if not has_errors else 1

def _execute_orch(args: argparse.Namespace) -> int:
    """Exécute le benchmark en mode orch."""
    # Charger les specs
    if args.models_config:
        paths = [args.models_config]
    else:
        paths = [DEFAULT_MODELS_CONFIG]

    try:
        specs = load_orch_specs(paths)
    except FileNotFoundError as exc:
        raise CLIError(f"Fichier models.json introuvable : {exc}") from exc

    if args.spec_orch:
        try:
            specs = [find_orch_spec(specs, args.spec_orch)]
        except ValueError as exc:
            raise CLIError(str(exc)) from exc

    # Charger les tâches
    tasks = _load_tasks_or_raise(args.task, args.quiet)

    # Plan
    if not args.quiet:
        print("📋 Plan (mode orch) :")
        print(f"  Configs : {len(specs)}")
        print(f"  Tâches  : {len(tasks)}")
        print(f"  Runs    : {args.runs} par cellule")
        print()
        for spec in specs:
            print(f"  🔧 {spec.spec_id} → {spec.models_config_path}")
        print()

    # Exécution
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

    # Sauvegarde
    report_path: Optional[Path] = None
    json_path: Optional[Path] = None

    if not args.no_save:
        try:
            report_path, json_path = save_report(
                cells,
                runs=args.runs,
                warmup=args.warmup,
            )
        except OSError as exc:
            print(f"❌ Écriture impossible : {exc}", file=sys.stderr)
            return 1

    # Résumé final
    print_summary(cells, report_path, json_path)

    has_errors = any(c.n_errors > 0 for c in cells)
    return 0 if not has_errors else 1


def main(argv: Optional[Sequence[str]] = None) -> int:
    """
    Point d'entrée du CLI. Retourne TOUJOURS un code de sortie (int).

    Returns:
        0 = succès, 1 = erreur utilisateur ou erreur d'exécution.
    """
    parser = build_parser()
    args = parser.parse_args(argv)

    # --- Modes spéciaux (pas de validation d'args) ---
    if args.list_specs:
        return _run_list_specs(args)
    if args.list_tasks:
        return _run_list_tasks(args)

    # --- Exécution standard ---
    try:
        _validate_args(args)
        if args.mode == "orch":
            return _execute_orch(args)
        if args.mode == "llm-prod":
            return _execute(args, prompt_source=ProdPromptSource())
        return _execute(args, prompt_source=BenchPromptSource())
    except CLIError as exc:
        print(f"❌ {exc}", file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        print("\n⏸️  Interrompu par l'utilisateur", file=sys.stderr)
        return 130  # Convention shell : SIGINT


if __name__ == "__main__":
    sys.exit(main())


__all__ = [
    "CLIError",
    "main",
    "build_parser",
    "print_specs",
    "print_tasks",
    "print_plan",
    "print_summary",
    "DESC_TRUNCATE",
    "_execute_orch",
]
