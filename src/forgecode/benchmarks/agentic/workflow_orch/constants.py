# benchmarks/agentic/workflow_orch/constants.py

"""Constantes du workflow orchestrateur."""

from __future__ import annotations

from pathlib import Path

DEFAULT_MODELS_CONFIG = Path("config/models.json")
DEFAULT_SANDBOX_TIMEOUT_S = 30.0
STEP_ORCH = "orchestrator"

# Répertoire des tâches (pour localiser external_tests/)
TASKS_DIR = Path(__file__).parent.parent / "tasks"
