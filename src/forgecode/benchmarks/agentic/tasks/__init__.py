# benchmarks/agentic/tasks/__init__.py

"""
Définitions des tâches du benchmark agentique.

Chaque tâche est un fichier JSON dans ce dossier, avec la structure :

    {
      "id": "fibonacci",
      "description": "Écrire fibonacci(n) avec tests unitaires",
      "initial_code": "",
      "test_command": "pytest tests/test_fibonacci.py",
      "expected": {
        "function_name": "fibonacci",
        "test_file": "tests/test_fibonacci.py",
        "min_tests": 3
      },
      "config": {
        "temperature": 0.0,
        "max_tokens": 1024
      }
    }

Le workflow agentique utilise :
    - initial_code : code de départ (vide pour from scratch)
    - test_command : commande pour valider le code final
    - expected     : critères objectifs

Tâches fournies (à venir Phase 1) :
    - fibonacci.json : écrire fibonacci + tests
    - bug_fix.json   : corriger un bug dans un code fourni
    - refactor.json  : refactorer une fonction en classe
    - feature.json   : ajouter une feature à un mini-projet

API publique :
    - load_task(task_id)  → charge une tâche précise
    - load_tasks()        → charge toutes les tâches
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


def load_external_tests(task: dict[str, Any]) -> str:
    """
    Charge les tests externes (vérité terrain) d'une tâche.

    Les tests externes sont stockés dans
    benchmarks/agentic/tasks/external_tests/<task_id>.py et
    référencés via ``expected.external_tests``.

    Contrairement à ``load_task``, cette fonction ne lève pas
    d'exception : elle retourne "" si le fichier est absent ou
    illisible. C'est le comportement attendu pour le benchmark
    (une tâche sans tests externes est valide).

    Args:
        task: Dictionnaire de tâche (issu de ``load_task``).

    Returns:
        Contenu du fichier de tests, ou "" si absent.
    """
    expected = task.get("expected", {}) or {}
    rel_path = expected.get("external_tests")
    if not rel_path:
        return ""

    full_path = TASKS_DIR / rel_path
    if not full_path.exists():
        return ""

    try:
        return full_path.read_text(encoding="utf-8")
    except OSError:
        return ""

__all__ = [
    "load_task",
    "load_tasks",
    "load_external_tests",
    "TASKS_DIR",
]
