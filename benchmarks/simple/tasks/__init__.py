# benchmarks/simple/tasks/__init__.py

"""
Définitions des tâches de benchmark simple.

Chaque tâche est un fichier JSON dans ce dossier, avec la structure :

    {
      "id": "plan",
      "description": "Générer un plan JSON pour une tâche simple",
      "system_prompt": "...",
      "user_prompt": "...",
      "expected": {
        "format": "json",
        "keys": ["goal", "steps"],
        "min_steps": 1
      },
      "scoring": "plan"
    }

Le champ `scoring` détermine quelle fonction du scorer
utiliser (voir benchmarks/simple/scorer.py).

Tâches fournies :
    - plan.json   : génération de plan JSON
    - code.json   : écriture de code Python
    - review.json : détection de bug dans un snippet

API publique :
    - load_tasks()        → charge toutes les tâches
    - load_task(task_id)  → charge une tâche précise
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any


TASKS_DIR = Path(__file__).parent


def load_task(task_id: str) -> dict[str, Any]:
    """
    Charge une tâche par son identifiant.

    Lève FileNotFoundError si la tâche n'existe pas.
    Lève ValueError si le JSON est invalide.
    """
    path = TASKS_DIR / f"{task_id}.json"

    if not path.exists():
        raise FileNotFoundError(
            f"Task '{task_id}' not found at {path}"
        )

    raw = path.read_text(encoding="utf-8")

    try:
        data = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise ValueError(
            f"Invalid JSON in task '{task_id}': {exc}"
        ) from exc

    if not isinstance(data, dict):
        raise ValueError(
            f"Task '{task_id}' must be a JSON object, "
            f"got {type(data).__name__}"
        )

    if "id" not in data:
        raise ValueError(
            f"Task '{task_id}' missing required field 'id'"
        )

    return data


def load_tasks() -> list[dict[str, Any]]:
    """
    Charge toutes les tâches du dossier.

    Retourne les tâches triées par identifiant.
    Ignore les fichiers qui ne sont pas des .json.
    """
    tasks: list[dict[str, Any]] = []

    for path in sorted(TASKS_DIR.glob("*.json")):
        task_id = path.stem
        try:
            tasks.append(load_task(task_id))
        except (FileNotFoundError, ValueError):
            # Un fichier JSON invalide ne doit pas casser
            # le chargement des autres tâches.
            continue

    return tasks


__all__ = ["load_task", "load_tasks", "TASKS_DIR"]
