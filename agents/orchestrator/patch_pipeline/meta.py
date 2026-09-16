# agents/orchestrator/patch_pipeline/meta.py

from __future__ import annotations

from typing import Any


def new_meta() -> dict[str, Any]:
    """Retourne un meta vide pour un nouveau cycle de pipeline."""
    return {
        "timeline": [],
        "patches": [],
        "reviews": [],
        "patch_diff": "",
        "path": "",
        "resolved_path": "",
        "backup_path": None,
        "rollback_success": None,
        "rollback_error": None,
        "last_error": None,
        "source_hash": None,
        "actual_source_hash": None,
        "target_hash": None,
        "actual_target_hash": None,
    }


def record(meta: dict[str, Any], entry: str) -> None:
    """Ajoute une entrée à la timeline du meta."""
    meta.setdefault("timeline", []).append(entry)


def set_error(meta: dict[str, Any], message: str, timeline_entry: str | None = None) -> None:
    """
    Enregistre une erreur dans le meta et, optionnellement,
    ajoute une entrée à la timeline.
    """
    meta["last_error"] = message
    if timeline_entry:
        record(meta, timeline_entry)
