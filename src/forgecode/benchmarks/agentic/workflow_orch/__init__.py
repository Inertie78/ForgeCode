# benchmarks/agentic/workflow_orch/__init__.py

"""
Workflow agentique via AgentOrchestrator (mode prod).

Package découpé en sous-modules :
    - constants       : chemins, timeout, STEP_ORCH
    - bootstrap       : build_orchestrator
    - extraction      : find_*_in_workspace, _extract_solution
    - workspace       : _write_initial_files, snapshot, cleanup
    - tests           : _build_default_tests
    - audit           : OrchRunContext
    - quality_measure : mesure pylint/xenon avant/après workflow (#31-bis)
    - runner          : run_workflow_orch, run_workflow_orch_sync

L'API publique reste identique à l'ancien module workflow_orch.py.
"""

from __future__ import annotations

from .audit import OrchRunContext
from .bootstrap import build_orchestrator
from .constants import (
    DEFAULT_MODELS_CONFIG,
    DEFAULT_SANDBOX_TIMEOUT_S,
    STEP_ORCH,
    TASKS_DIR,
)

from .extraction import (
    _format_multi_files_for_scoring,
    find_all_files_in_workspace,
    find_solution_in_workspace,
)
from .quality_measure import (
    build_quality_metrics,
    list_quality_files,
    measure_quality,
)

from .runner import run_workflow_orch, run_workflow_orch_sync

__all__ = [
    "OrchRunContext",
    "build_orchestrator",
    "run_workflow_orch",
    "run_workflow_orch_sync",
    "DEFAULT_MODELS_CONFIG",
    "DEFAULT_SANDBOX_TIMEOUT_S",
    "STEP_ORCH",
    "TASKS_DIR",
    "find_all_files_in_workspace",
    "find_solution_in_workspace",
    "_format_multi_files_for_scoring",
    "build_quality_metrics",
    "list_quality_files",
    "measure_quality",
]
