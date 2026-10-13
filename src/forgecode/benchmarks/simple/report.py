# src/forgecode/benchmarks/simple/report.py

"""
Rendu markdown du rapport de benchmark + export JSON.

Prend une liste de CellSummary et produit :
    - un rapport markdown lisible (tableau, verdicts)
    - un JSON structuré (metadata + cells) pour le loader du ranking

Responsabilités :
    - render()      → string markdown
    - render_json() → string JSON
    - write()       → écrit le markdown
    - write_runs()  → écrit l'archive JSON + symlink current.json

Ne fait pas :
    - l'exécution du benchmark (voir harness.py)
    - le CLI (voir run.py)
    - le classement (voir benchmarks/ranking/)

Design :
    - markdown pur, lisible dans n'importe quel viewer
    - pas de dépendance externe (pas de tabulate, pas de pandas)
    - tri déterministe pour reproductibilité
    - JSON stable : même format que ce que loader.py attend
    - archive horodatée + symlink current.json (pattern agentic)
"""

from __future__ import annotations

import datetime as dt
import json
import platform
from pathlib import Path
from typing import Any, Optional

from forgecode.benchmarks.simple.harness import (
    CellSummary,
    LLAMA_CPP_MODEL_PATH,
    OLLAMA_MODEL_NAME,
)


# ---------------------------------------------------------------------------
# CONSTANTES
# ---------------------------------------------------------------------------

SIMPLE_DIR = Path(__file__).parent
DEFAULT_REPORT_PATH = SIMPLE_DIR / "report.md"
RUNS_DIR = SIMPLE_DIR / "runs"
CURRENT_JSON = RUNS_DIR / "current.json"


# ---------------------------------------------------------------------------
# HELPERS
# ---------------------------------------------------------------------------


def _fmt_float(value: float, precision: int = 2) -> str:
    """Formate un float avec une précision donnée."""
    return f"{value:.{precision}f}"


def _fmt_optional_int(value: Optional[int]) -> str:
    """Formate un Optional[int] pour l'affichage tableau."""
    return "—" if value is None else str(value)


def _cell_key(cell: CellSummary) -> tuple[str, str, int]:
    """
    Clé de tri déterministe pour les cellules :
        (task_id, backend, n_gpu_layers)
    """
    return (
        cell.task_id,
        cell.backend,
        cell.n_gpu_layers if cell.n_gpu_layers is not None else -999,
    )


# ---------------------------------------------------------------------------
# MÉTADONNÉES
# ---------------------------------------------------------------------------


def _render_metadata(
    n_cells: int,
    runs: int,
    warmup: int,
) -> str:
    """Bloc de métadonnées en tête de rapport."""
    now = dt.datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    return (
        f"# Benchmark ForgeCode — Ollama vs llama.cpp\n\n"
        f"**Date** : {now}  \n"
        f"**Modèle** : `{OLLAMA_MODEL_NAME}` (Ollama) "
        f"vs `{Path(LLAMA_CPP_MODEL_PATH).name}` (llama.cpp)  \n"
        f"**Cellules** : {n_cells}  \n"
        f"**Runs mesurés par cellule** : {runs}  \n"
        f"**Warmup (jeté) par cellule** : {warmup}  \n"
        f"**OS** : {platform.system()} {platform.release()}  \n"
        f"**Python** : {platform.python_version()}  \n"
        f"\n---\n\n"
    )


# ---------------------------------------------------------------------------
# TABLEAU PRINCIPAL
# ---------------------------------------------------------------------------


_HEADERS = [
    "Task",
    "Backend",
    "n_gpu_layers",
    "Latency (s)",
    "TTFT (s)",
    "tok/s",
    "VRAM peak (MB)",
    "RAM peak (MB)",
    "Score",
    "Pass",
    "Errors",
]


def _render_row(cell: CellSummary) -> str:
    """Rend une ligne du tableau principal."""
    return (
        f"| {cell.task_id} "
        f"| {cell.backend} "
        f"| {_fmt_optional_int(cell.n_gpu_layers)} "
        f"| {_fmt_float(cell.latency_mean_s, 3)} "
        f"| {_fmt_float(cell.ttft_mean_s, 3)} "
        f"| {_fmt_float(cell.tokens_per_s_mean, 2)} "
        f"| {_fmt_float(cell.vram_peak_mean_mb, 0)} "
        f"| {_fmt_float(cell.ram_peak_mean_mb, 0)} "
        f"| {_fmt_float(cell.score_mean, 3)} "
        f"| {_fmt_float(cell.pass_rate * 100, 0)}% "
        f"| {cell.n_errors} |"
    )


def _render_main_table(cells: list[CellSummary]) -> str:
    """Tableau principal : une ligne par cellule."""
    sorted_cells = sorted(cells, key=_cell_key)

    header = "| " + " | ".join(_HEADERS) + " |"
    sep = "|" + "|".join(["---"] * len(_HEADERS)) + "|"

    lines = [header, sep]
    for cell in sorted_cells:
        lines.append(_render_row(cell))

    return "\n".join(lines) + "\n\n"


# ---------------------------------------------------------------------------
# VERDICT PAR TÂCHE
# ---------------------------------------------------------------------------


def _best_cell_for_task(
    cells: list[CellSummary],
    task_id: str,
) -> Optional[CellSummary]:
    """
    Sélectionne la meilleure cellule pour une tâche.

    Critère composite :
        1. score_mean le plus élevé
        2. puis latency_mean_s le plus bas
        3. puis pass_rate le plus élevé
    """
    candidates = [c for c in cells if c.task_id == task_id and c.n_errors == 0]
    if not candidates:
        return None

    return min(
        candidates,
        key=lambda c: (
            -c.score_mean,
            c.latency_mean_s,
            -c.pass_rate,
        ),
    )


def _render_task_verdicts(cells: list[CellSummary]) -> str:
    """Verdict par tâche : meilleure cellule + justification."""
    task_ids = sorted({c.task_id for c in cells})

    lines = ["## Verdict par tâche\n"]
    for tid in task_ids:
        best = _best_cell_for_task(cells, tid)
        if best is None:
            lines.append(f"- **{tid}** : aucune cellule valide\n")
            continue

        gpu = _fmt_optional_int(best.n_gpu_layers)
        lines.append(
            f"- **{tid}** → `{best.backend}` (n_gpu_layers={gpu}) : "
            f"score={_fmt_float(best.score_mean, 3)}, "
            f"latency={_fmt_float(best.latency_mean_s, 3)}s, "
            f"tok/s={_fmt_float(best.tokens_per_s_mean, 2)}, "
            f"pass={_fmt_float(best.pass_rate * 100, 0)}%"
        )

    return "\n".join(lines) + "\n\n"


# ---------------------------------------------------------------------------
# VERDICT GLOBAL
# ---------------------------------------------------------------------------


def _filter_valid_cells(
    cells: list[CellSummary],
    backend: str,
    n_gpu_layers: Optional[int] = None,
) -> list[CellSummary]:
    """
    Filtre les cellules : backend, éventuellement n_gpu_layers,
    puis ne garde que les valides (0 erreur, au moins 1 run).
    """
    subset = [c for c in cells if c.backend == backend]
    if n_gpu_layers is not None:
        subset = [c for c in subset if c.n_gpu_layers == n_gpu_layers]
    return [c for c in subset if c.n_errors == 0 and c.n_runs > 0]


def _mean_of(cells: list[CellSummary], attr: str) -> float:
    """Moyenne d'un attribut sur une liste non vide."""
    return sum(getattr(c, attr) for c in cells) / len(cells)


def _aggregate_by_backend(
    cells: list[CellSummary],
    backend: str,
    n_gpu_layers: Optional[int] = None,
) -> dict[str, float]:
    """
    Agrège les métriques d'un backend (et éventuellement d'une
    variante n_gpu_layers) sur toutes les tâches.
    """
    valid = _filter_valid_cells(cells, backend, n_gpu_layers)

    if not valid:
        return {
            "score_mean": 0.0,
            "latency_mean_s": 0.0,
            "tokens_per_s_mean": 0.0,
            "vram_peak_mean_mb": 0.0,
            "n_cells": 0,
        }

    return {
        "score_mean": _mean_of(valid, "score_mean"),
        "latency_mean_s": _mean_of(valid, "latency_mean_s"),
        "tokens_per_s_mean": _mean_of(valid, "tokens_per_s_mean"),
        "vram_peak_mean_mb": _mean_of(valid, "vram_peak_mean_mb"),
        "n_cells": len(valid),
    }

def _render_global_verdict(cells: list[CellSummary]) -> str:
    """Verdict global : comparaison backend par backend."""
    ollama = _aggregate_by_backend(cells, "ollama")

    llama_variants: dict[int, dict[str, float]] = {}
    _llama_layers = {
        c.n_gpu_layers
        for c in cells
        if c.backend == "llama_cpp" and c.n_gpu_layers is not None
    }
    for n in sorted(_llama_layers):
        llama_variants[n] = _aggregate_by_backend(cells, "llama_cpp", n)

    lines = ["## Verdict global\n"]

    # Ollama
    lines.append(
        f"### Ollama (`{OLLAMA_MODEL_NAME}`)\n\n"
        f"- Score moyen : {_fmt_float(ollama['score_mean'], 3)}\n"
        f"- Latence moyenne : {_fmt_float(ollama['latency_mean_s'], 3)} s\n"
        f"- Débit moyen : {_fmt_float(ollama['tokens_per_s_mean'], 2)} tok/s\n"
        f"- VRAM pic moyenne : {_fmt_float(ollama['vram_peak_mean_mb'], 0)} MB\n"
        f"- Cellules valides : {int(ollama['n_cells'])}\n"
    )

    # llama.cpp
    lines.append("### llama.cpp\n")
    if not llama_variants:
        lines.append("- Aucune cellule valide\n")
    else:
        for n, stats in llama_variants.items():
            lines.append(
                f"#### n_gpu_layers = {n}\n\n"
                f"- Score moyen : {_fmt_float(stats['score_mean'], 3)}\n"
                f"- Latence moyenne : {_fmt_float(stats['latency_mean_s'], 3)} s\n"
                f"- Débit moyen : {_fmt_float(stats['tokens_per_s_mean'], 2)} tok/s\n"
                f"- VRAM pic moyenne : {_fmt_float(stats['vram_peak_mean_mb'], 0)} MB\n"
                f"- Cellules valides : {int(stats['n_cells'])}\n"
            )

    return "\n".join(lines) + "\n"


# ---------------------------------------------------------------------------
# RENDU MARKDOWN
# ---------------------------------------------------------------------------


def render(
    cells: list[CellSummary],
    runs: int = 5,
    warmup: int = 1,
) -> str:
    """
    Produit le rapport markdown complet.

    Args:
        cells  : liste de CellSummary (résultats du benchmark)
        runs   : nombre de runs par cellule (pour les métadonnées)
        warmup : nombre de warmups par cellule (pour les métadonnées)

    Retourne une string markdown.
    """
    parts = [
        _render_metadata(len(cells), runs, warmup),
        "## Résultats par cellule\n\n",
        _render_main_table(cells),
        _render_task_verdicts(cells),
        _render_global_verdict(cells),
    ]
    return "".join(parts)


# ---------------------------------------------------------------------------
# RENDU JSON
# ---------------------------------------------------------------------------


def _build_metadata(runs: int, warmup: int) -> dict[str, Any]:
    """
    Métadonnées du run, pour le JSON.

    Doit rester compatible avec ce que loader.py lit.
    """
    return {
        "generated_at": dt.datetime.now().isoformat(timespec="seconds"),
        "runs": runs,
        "warmup": warmup,
        "os": f"{platform.system()} {platform.release()}",
        "python": platform.python_version(),
    }


def render_json(
    cells: list[CellSummary],
    runs: int = 5,
    warmup: int = 1,
) -> str:
    """
    Produit le JSON structuré du rapport.

    Structure :
        {
          "metadata": {
            "generated_at": "2026-10-07T22:15:00",
            "runs": 5,
            "warmup": 1,
            "os": "...",
            "python": "3.11.x"
          },
          "cells": [
            {
              "spec_id": "llama3.1-8b-q4km-ollama",
              "canonical_id": "llama3.1-8b-q4km",
              "backend": "ollama",
              "model_name": "llama3.1:8b",
              "device": "auto",
              "n_gpu_layers": null,
              "task_id": "plan",
              "score_mean": 0.85,
              ...
            }
          ]
        }

    Ce format est celui attendu par loader.load_simple_cells().
    """
    payload = {
        "metadata": _build_metadata(runs, warmup),
        "cells": [c.to_dict() for c in cells],
    }
    return json.dumps(payload, indent=2, ensure_ascii=False)


# ---------------------------------------------------------------------------
# ÉCRITURE
# ---------------------------------------------------------------------------


def write(
    cells: list[CellSummary],
    output_path: Path,
    runs: int = 5,
    warmup: int = 1,
) -> Path:
    """
    Écrit le rapport markdown dans un fichier.

    Retourne le chemin du fichier écrit.
    """
    content = render(cells, runs=runs, warmup=warmup)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(content, encoding="utf-8")
    return output_path


def write_runs(
    cells: list[CellSummary],
    runs_dir: Optional[Path] = None,
    runs: int = 5,
    warmup: int = 1,
) -> Path:
    """
    Écrit l'archive JSON dans runs/<timestamp>.json + symlink current.json.

    Pattern identique à agentic/report.py :
        - runs/<timestamp>.json  (archive permanente)
        - runs/current.json      (symlink vers le dernier)

    Returns:
        Le chemin du fichier horodaté écrit.
    """
    target_dir = runs_dir or RUNS_DIR
    target_dir.mkdir(parents=True, exist_ok=True)

    ts = dt.datetime.now().strftime("%Y-%m-%d_%H%M%S")
    json_path = target_dir / f"{ts}.json"
    json_path.write_text(
        render_json(cells, runs=runs, warmup=warmup),
        encoding="utf-8",
    )

    # Symlink current.json (remplace l'ancien si présent)
    current = target_dir / "current.json"
    if current.exists() or current.is_symlink():
        current.unlink()
    current.symlink_to(json_path.name)

    return json_path


__all__ = [
    "render",
    "render_json",
    "write",
    "write_runs",
    "RUNS_DIR",
    "CURRENT_JSON",
    "DEFAULT_REPORT_PATH",
]
