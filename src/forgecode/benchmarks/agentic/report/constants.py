# benchmarks/agentic/report/constants.py

"""Constantes partagées du rapport agentique."""

from __future__ import annotations

from pathlib import Path

AGENTIC_DIR = Path(__file__).parent.parent
REPORT_PATH = AGENTIC_DIR / "report.md"
RUNS_DIR = AGENTIC_DIR / "runs"
CURRENT_JSON = RUNS_DIR / "current.json"

# Seuils d'alerte (fixes, validés)
THRESHOLD_MARKDOWN_STRIPPED = 0.20
THRESHOLD_REVIEWER_DISAGREEMENT = 0.15
THRESHOLD_FALSE_POSITIVES = 0.10
THRESHOLD_DEBUGGER_USED = 0.50
THRESHOLD_SANDBOX_TIMEOUT = 0.05
THRESHOLD_ERRORS_UNFIXED = 0.30
THRESHOLD_LOW_SCORE_TASK = 0.50
THRESHOLD_REVIEWER_FALSE_POSITIVE = 0.15
