# benchmarks/agentic/report/persistence.py

"""Persistance du rapport (markdown + JSON horodaté + symlink)."""

from __future__ import annotations

import json
import os
from datetime import datetime
from pathlib import Path
from typing import Any, Optional

from forgecode.benchmarks.agentic.harness import CellSummaryAgentic
from forgecode.benchmarks.agentic.spec import LLMSpec

from .constants import REPORT_PATH, RUNS_DIR
from .markdown import render_markdown


def _build_json_payload(
    cells: list[CellSummaryAgentic],
    runs: int,
    warmup: int,
    generated_at: datetime,
) -> dict[str, Any]:
    """Construit le dump JSON horodaté."""
    return {
        "generated_at": generated_at.isoformat(timespec="seconds"),
        "runs": runs,
        "warmup": warmup,
        "n_cells": len(cells),
        "cells": [c.to_dict(include_runs=True) for c in cells],
    }


def _write_current_symlink(
    current: Path,
    json_path: Path,
    payload: dict[str, Any],
) -> None:
    """Écrit le symlink current.json (fallback copie si non supporté)."""
    try:
        if current.is_symlink() or current.exists():
            current.unlink()
        os.symlink(json_path.name, current)
    except (OSError, NotImplementedError):
        current.write_text(
            json.dumps(payload, indent=2, ensure_ascii=False),
            encoding="utf-8",
        )


def save_report(
    cells: list[CellSummaryAgentic],
    *,
    runs: int = 1,
    warmup: int = 0,
    report_path: Path = REPORT_PATH,
    runs_dir: Path = RUNS_DIR,
    specs: Optional[list[LLMSpec]] = None,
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
    md = render_markdown(
        cells,
        specs=specs,
        runs=runs,
        warmup=warmup,
        generated_at=when,
    )
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text(md, encoding="utf-8")

    # --- JSON horodaté ---
    runs_dir.mkdir(parents=True, exist_ok=True)
    ts = when.strftime("%Y-%m-%d_%H%M%S")
    json_path = runs_dir / f"{ts}.json"
    payload = _build_json_payload(cells, runs, warmup, when)
    json_path.write_text(
        json.dumps(payload, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )

    # --- Symlink current.json ---
    _write_current_symlink(runs_dir / "current.json", json_path, payload)

    return report_path, json_path
