# benchmarks/ranking/report.py

"""
Rapport markdown du classement pondéré.

Transforme un classement (list[RankedModel] + recommandations) en
rapport lisible :
    - tableau récapitulatif (rang, composite, contributions)
    - décomposition par métrique
    - recommandations par rôle (qualité, vitesse, économie)

Écrit aussi :
    - benchmarks/ranking/report.md          (dernier run, écrasé)
    - benchmarks/ranking/runs/<ts>.json     (archive horodatée)
    - benchmarks/ranking/runs/current.json  (symlink vers le dernier)

Responsabilités :
    - rendre le markdown
    - persister rapport + dump JSON

Ne fait pas :
    - calculer le classement (voir ranker.rank)
    - calculer les recommandations (voir ranker.recommend)
    - normaliser les métriques (voir normalizer.py)
    - charger les poids (voir weights.py)

Design :
    - même pattern que benchmarks/agentic/report.py
    - fichier unique (report.md) + archives horodatées
    - les classements par profil sont calculés UNE FOIS en amont,
      puis passés au rendu et au dump JSON
    - identité affichée : canonical_id (backend, device) — lisible
      et suffisant pour distinguer deux configs du même modèle
"""

from __future__ import annotations

import json
import os
from datetime import datetime
from pathlib import Path
from typing import Any, Optional

from forgecode.benchmarks.ranking.ranker import (
    PROFILE_LABELS,
    RankedCell,
    RankedModel,
    Recommendation,
    rank,
    recommend,
)
from forgecode.benchmarks.ranking.weights import (
    DEFAULT_PROFILE,
    PROFILES,
    list_profiles,
)


# ---------------------------------------------------------------------------
# CONSTANTES
# ---------------------------------------------------------------------------

RANKING_DIR = Path(__file__).parent
REPORT_PATH = RANKING_DIR / "report.md"
RUNS_DIR = RANKING_DIR / "runs"


# ---------------------------------------------------------------------------
# CALCUL EN AMONT
# ---------------------------------------------------------------------------


def _compute_all_rankings(
    cells: list[RankedCell],
) -> dict[str, list[RankedModel]]:
    """
    Calcule le classement pour tous les profils (une seule fois).

    Returns:
        {profil: [RankedModel, ...]}
    """
    return {prof: rank(cells, profile=prof) for prof in list_profiles()}


# ---------------------------------------------------------------------------
# HELPERS D'AFFICHAGE
# ---------------------------------------------------------------------------


def _fmt_score(x: float) -> str:
    return f"{x:.3f}"


def _metric_columns(profile: str) -> list[str]:
    """Liste les métriques d'un profil (triées)."""
    return sorted(PROFILES[profile].keys())


def _fmt_model_label(r: RankedModel) -> str:
    """
    Identité lisible d'un modèle classé :
        canonical_id (backend, device)

    Fallback sur spec_id si canonical_id absent (données anciennes).
    """
    raw = r.raw
    canonical = r.canonical_id or r.spec_id
    if raw and (raw.backend or raw.device):
        parts = [p for p in (raw.backend, raw.device) if p]
        return f"`{canonical}` ({', '.join(parts)})"
    return f"`{canonical}`"


# ---------------------------------------------------------------------------
# RENDU MARKDOWN
# ---------------------------------------------------------------------------


def _render_ranking_table(
    ranked: list[RankedModel],
    profile: str,
) -> list[str]:
    """Rend le tableau de classement pour un profil donné."""
    metrics = _metric_columns(profile)
    header = (
        "| Rang | Modèle | Composite | " + " | ".join(metrics) + " |"
    )
    separator = "|---|---|---|" + "|".join(["---"] * len(metrics)) + "|"

    lines = [header, separator]
    for r in ranked:
        contributions = " | ".join(
            _fmt_score(r.contributions.get(m, 0.0)) for m in metrics
        )
        label = _fmt_model_label(r)
        lines.append(
            f"| {r.rank} | {label} | {_fmt_score(r.composite)} | "
            f"{contributions} |"
        )
    return lines


def _render_recommendations(
    recommendations: list[Recommendation],
) -> list[str]:
    """Rend le tableau de recommandations."""
    if not recommendations:
        return ["_Aucune recommandation._"]

    lines = [
        "| Profil | Modèle recommandé | Composite |",
        "|---|---|---|",
    ]
    for rec in recommendations:
        label = rec.canonical_id or rec.spec_id
        lines.append(
            f"| {rec.label} | `{label}` | "
            f"{_fmt_score(rec.composite)} |"
        )
    return lines


def _render_weights_details() -> list[str]:
    """Rend la section repliable des poids par profil."""
    lines: list[str] = ["<details>", "<summary>Poids par profil</summary>", ""]
    for prof in list_profiles():
        lines.append(f"**{prof}** :")
        lines.append("")
        lines.append("| Métrique | Poids |")
        lines.append("|---|---|")
        for metric, weight in sorted(PROFILES[prof].items()):
            lines.append(f"| {metric} | {weight:.2f} |")
        lines.append("")
    lines.append("</details>")
    return lines


def render_markdown(
    cells: list[RankedCell],
    *,
    profile: str = DEFAULT_PROFILE,
    generated_at: Optional[datetime] = None,
) -> str:
    """
    Rend le rapport markdown complet.

    Args:
        cells        : cellules brutes (RankedCell)
        profile      : profil principal (affiché en en-tête)
        generated_at : date (défaut : maintenant)

    Returns:
        Le rapport en markdown.
    """
    when = generated_at or datetime.now()
    ts = when.strftime("%Y-%m-%d %H:%M")

    lines: list[str] = []
    lines.append("# Classement pondéré — ForgeCode")
    lines.append("")
    lines.append(f"**Date** : {ts}")
    lines.append(f"**Modèles classés** : {len(cells)}")
    lines.append(f"**Profil principal** : {profile}")
    lines.append("")

    if not cells:
        lines.append("_Aucune donnée à classer._")
        lines.append("")
        return "\n".join(lines)

    # --- Recommandations ---
    lines.append("## 🏆 Recommandations")
    lines.append("")
    lines.extend(_render_recommendations(recommend(cells)))
    lines.append("")

    # --- Classement par profil ---
    lines.append("## 📊 Classement par profil")
    lines.append("")
    for prof, ranked in _compute_all_rankings(cells).items():
        if not ranked:
            continue
        lines.append(f"### {PROFILE_LABELS.get(prof, prof)} (`{prof}`)")
        lines.append("")
        lines.extend(_render_ranking_table(ranked, prof))
        lines.append("")

    # --- Détails techniques ---
    lines.append("## 🔍 Détails techniques")
    lines.append("")
    lines.extend(_render_weights_details())
    lines.append("")

    return "\n".join(lines)


# ---------------------------------------------------------------------------
# PERSISTANCE
# ---------------------------------------------------------------------------


def _build_json_payload(
    cells: list[RankedCell],
    profile: str,
    generated_at: datetime,
) -> dict[str, Any]:
    """Construit le dump JSON horodaté."""
    rankings = _compute_all_rankings(cells)
    return {
        "generated_at": generated_at.isoformat(timespec="seconds"),
        "profile": profile,
        "n_cells": len(cells),
        "cells": [c.to_dict() for c in cells],
        "rankings": {
            prof: [r.to_dict() for r in ranked]
            for prof, ranked in rankings.items()
        },
        "recommendations": [r.to_dict() for r in recommend(cells)],
    }


def save_report(
    cells: list[RankedCell],
    *,
    profile: str = DEFAULT_PROFILE,
    report_path: Path = REPORT_PATH,
    runs_dir: Path = RUNS_DIR,
    generated_at: Optional[datetime] = None,
) -> tuple[Path, Path]:
    """
    Sauvegarde le rapport markdown + le dump JSON horodaté.

    Écrit :
        - report_path           (écrasé)
        - runs_dir/<ts>.json    (archive)
        - runs_dir/current.json (symlink vers l'archive)

    Returns:
        (chemin_du_markdown, chemin_du_json_horodaté)
    """
    when = generated_at or datetime.now()

    # --- Markdown ---
    md = render_markdown(cells, profile=profile, generated_at=when)
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text(md, encoding="utf-8")

    # --- JSON horodaté ---
    runs_dir.mkdir(parents=True, exist_ok=True)
    ts = when.strftime("%Y-%m-%d_%H%M%S")
    json_path = runs_dir / f"{ts}.json"
    payload = _build_json_payload(cells, profile, when)
    json_path.write_text(
        json.dumps(payload, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )

    # --- Symlink current.json ---
    current = runs_dir / "current.json"
    try:
        if current.is_symlink() or current.exists():
            current.unlink()
        os.symlink(json_path.name, current)
    except (OSError, NotImplementedError):
        current.write_text(
            json.dumps(payload, indent=2, ensure_ascii=False),
            encoding="utf-8",
        )

    return report_path, json_path


__all__ = [
    "render_markdown",
    "save_report",
    "REPORT_PATH",
    "RUNS_DIR",
]
