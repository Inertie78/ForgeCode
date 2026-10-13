# benchmarks/agentic/report/__init__.py

"""
Rapport markdown du benchmark agentique.

Package découpé en sous-modules :
    - constants   : chemins + seuils
    - alerts      : Alert + compute_alerts
    - aggregation : aggregate_by_spec / aggregate_by_task
    - markdown    : render_markdown
    - persistence : save_report

L'API publique reste identique à l'ancien module report.py.
"""

from __future__ import annotations

from .aggregation import aggregate_by_spec, aggregate_by_task
from .alerts import Alert, compute_alerts
from .constants import (
    AGENTIC_DIR,
    CURRENT_JSON,
    REPORT_PATH,
    RUNS_DIR,
    THRESHOLD_DEBUGGER_USED,
    THRESHOLD_ERRORS_UNFIXED,
    THRESHOLD_FALSE_POSITIVES,
    THRESHOLD_LOW_SCORE_TASK,
    THRESHOLD_MARKDOWN_STRIPPED,
    THRESHOLD_REVIEWER_DISAGREEMENT,
    THRESHOLD_REVIEWER_FALSE_POSITIVE,
    THRESHOLD_SANDBOX_TIMEOUT,
)
from .markdown import render_markdown
from .persistence import save_report

__all__ = [
    "Alert",
    "compute_alerts",
    "aggregate_by_spec",
    "aggregate_by_task",
    "render_markdown",
    "save_report",
    "AGENTIC_DIR",
    "REPORT_PATH",
    "RUNS_DIR",
    "CURRENT_JSON",
    "THRESHOLD_MARKDOWN_STRIPPED",
    "THRESHOLD_REVIEWER_DISAGREEMENT",
    "THRESHOLD_FALSE_POSITIVES",
    "THRESHOLD_DEBUGGER_USED",
    "THRESHOLD_SANDBOX_TIMEOUT",
    "THRESHOLD_ERRORS_UNFIXED",
    "THRESHOLD_LOW_SCORE_TASK",
    "THRESHOLD_REVIEWER_FALSE_POSITIVE",
]
