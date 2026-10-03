# benchmarks/ranking/loader.py

"""
Chargement des résultats de benchmarks pour le ranking.

Lit :
    - benchmarks/agentic/runs/current.json   (agentique)
    - benchmarks/simple/runs/current.json    (simple, si dispo)

Produit :
    - list[RankedCell] : une cellule par spec, avec les métriques
      disponibles (les manquantes restent à 0.0)

Responsabilités :
    - lire les JSON horodatés (ou current.json)
    - joindre simple + agentique sur spec_id
    - construire les RankedCell

Ne fait pas :
    - calculer le classement (voir ranker.py)
    - rendre le rapport (voir report.py)

Design :
    - jointure sur spec_id (à défaut, model_id tronqué)
    - tolérant : si un fichier manque, l'autre est utilisé seul
    - aucune exception levée : retourne [] si rien à charger
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Optional

from forgecode.benchmarks.ranking.ranker import RankedCell


# ---------------------------------------------------------------------------
# CONSTANTES
# ---------------------------------------------------------------------------

REPO_ROOT = Path(__file__).resolve().parents[2]
AGENTIC_RUNS_DIR = REPO_ROOT / "benchmarks" / "agentic" / "runs"
SIMPLE_RUNS_DIR = REPO_ROOT / "benchmarks" / "simple" / "runs"


# ---------------------------------------------------------------------------
# LECTURE BAS-NIVEAU
# ---------------------------------------------------------------------------


def _load_json(path: Path) -> Optional[dict[str, Any]]:
    """Charge un JSON, retourne None si erreur."""
    if not path.exists():
        return None
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        return None


def _find_latest_json(runs_dir: Path) -> Optional[Path]:
    """Trouve le JSON le plus récent d'un dossier runs/."""
    if not runs_dir.exists():
        return None

    # Priorité à current.json si c'est un vrai fichier ou un symlink valide
    current = runs_dir / "current.json"
    if current.exists():
        return current

    jsons = sorted(runs_dir.glob("*.json"))
    if not jsons:
        return None
    return jsons[-1]


# ---------------------------------------------------------------------------
# CHARGEMENT AGENTIQUE
# ---------------------------------------------------------------------------


def load_agentic_cells(
    runs_dir: Optional[Path] = None,
) -> list[RankedCell]:
    """
    Charge les cellules depuis benchmarks/agentic/runs/.

    Agrège les cellules par spec_id :
        - score_agentic : moyenne des score_mean par tâche
        - success_rate  : moyenne des pass_rate par tâche
        - turns_mean    : moyenne des turns_mean par tâche
        - errors_fixed_mean : moyenne des errors_fixed_mean
        - tokens_total  : somme des total_tokens (0 si absent)
    """
    source_dir = runs_dir or AGENTIC_RUNS_DIR
    json_path = _find_latest_json(source_dir)
    if json_path is None:
        return []

    payload = _load_json(json_path)
    if not payload:
        return []

    cells_raw = payload.get("cells", [])
    if not cells_raw:
        return []

    # Agrégation par spec_id
    by_spec: dict[str, dict[str, Any]] = {}
    for cell in cells_raw:
        spec_id = cell.get("spec_id")
        if not spec_id:
            continue
        entry = by_spec.setdefault(
            spec_id,
            {
                "score_agentic": [],
                "success_rate": [],
                "turns_mean": [],
                "errors_fixed_mean": [],
                "tokens_total": 0,
            },
        )
        entry["score_agentic"].append(float(cell.get("score_mean", 0.0)))
        entry["success_rate"].append(float(cell.get("pass_rate", 0.0)))
        entry["turns_mean"].append(float(cell.get("turns_mean", 0.0)))
        entry["errors_fixed_mean"].append(
            float(cell.get("errors_fixed_mean", 0.0))
        )
        entry["tokens_total"] += int(cell.get("total_tokens", 0) or 0)

    cells: list[RankedCell] = []
    for spec_id, agg in sorted(by_spec.items()):
        n = len(agg["score_agentic"]) or 1
        cells.append(
            RankedCell(
                spec_id=spec_id,
                score_agentic=sum(agg["score_agentic"]) / n,
                success_rate=sum(agg["success_rate"]) / n,
                turns_mean=sum(agg["turns_mean"]) / n,
                errors_fixed_mean=sum(agg["errors_fixed_mean"]) / n,
                tokens_total=agg["tokens_total"],
            )
        )

    return cells


# ---------------------------------------------------------------------------
# CHARGEMENT SIMPLE
# ---------------------------------------------------------------------------


def load_simple_cells(
    runs_dir: Optional[Path] = None,
) -> list[RankedCell]:
    """
    Charge les cellules depuis benchmarks/simple/runs/.

    Format attendu (si le fichier existe) :
        {"cells": [{"backend": ..., "spec_id": ..., "latency_mean_s": ...,
                    "tokens_per_s_mean": ..., "score_mean": ...}]}

    Tolérant : retourne [] si le format est différent ou le fichier absent.
    """
    source_dir = runs_dir or SIMPLE_RUNS_DIR
    json_path = _find_latest_json(source_dir)
    if json_path is None:
        return []

    payload = _load_json(json_path)
    if not payload:
        return []

    cells_raw = payload.get("cells", [])
    if not cells_raw:
        return []

    cells: list[RankedCell] = []
    for cell in cells_raw:
        # Convention : on utilise "spec_id" si présent, sinon
        # "backend::model_name"
        spec_id = cell.get("spec_id")
        if not spec_id:
            backend = cell.get("backend", "unknown")
            model = cell.get("model_name") or cell.get("model_id", "unknown")
            spec_id = f"{backend}::{model}"

        cells.append(
            RankedCell(
                spec_id=spec_id,
                score_simple=float(cell.get("score_mean", 0.0)),
                latency_s=float(cell.get("latency_mean_s", 0.0)),
                tok_per_s=float(cell.get("tokens_per_s_mean", 0.0)),
            )
        )

    return cells


# ---------------------------------------------------------------------------
# JOINTURE
# ---------------------------------------------------------------------------


def merge_cells(
    agentic: list[RankedCell],
    simple: list[RankedCell],
) -> list[RankedCell]:
    """
    Joint les cellules simple + agentique sur spec_id.

    - Si spec_id présent des deux côtés → fusion
    - Si présent d'un seul → conservé tel quel (métriques à 0.0 de l'autre)
    - Ordre : stable, trié par spec_id
    """
    by_id: dict[str, RankedCell] = {}

    for cell in agentic:
        by_id[cell.spec_id] = cell

    for cell in simple:
        if cell.spec_id in by_id:
            existing = by_id[cell.spec_id]
            existing.score_simple = cell.score_simple
            existing.latency_s = cell.latency_s
            existing.tok_per_s = cell.tok_per_s
        else:
            by_id[cell.spec_id] = cell

    return [by_id[k] for k in sorted(by_id)]


# ---------------------------------------------------------------------------
# API PUBLIQUE
# ---------------------------------------------------------------------------


def load_all_cells(
    agentic_runs_dir: Optional[Path] = None,
    simple_runs_dir: Optional[Path] = None,
) -> list[RankedCell]:
    """
    Charge et fusionne toutes les cellules disponibles.

    Returns:
        list[RankedCell], potentiellement vide.
    """
    agentic = load_agentic_cells(agentic_runs_dir)
    simple = load_simple_cells(simple_runs_dir)
    return merge_cells(agentic, simple)


__all__ = [
    "load_agentic_cells",
    "load_simple_cells",
    "merge_cells",
    "load_all_cells",
    "AGENTIC_RUNS_DIR",
    "SIMPLE_RUNS_DIR",
]
