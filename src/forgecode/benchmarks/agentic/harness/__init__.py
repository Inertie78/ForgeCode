# benchmarks/agentic/harness/__init__.py

"""
Harnais du benchmark agentique.

Package découpé en sous-modules :
    - constants     : DEFAULT_*
    - stats         : helpers statistiques
    - summary       : CellSummaryAgentic + finalize découpée
    - runners       : _run_once, _run_cell (llm + orch)
    - orchestration : run_benchmark_agentic, run_benchmark_orch
    - sync          : wrappers synchrones

L'API publique reste identique à l'ancien module harness.py.
"""

from __future__ import annotations

from .constants import (
    DEFAULT_MAX_DEBUG_ATTEMPTS,
    DEFAULT_RUNS,
    DEFAULT_SANDBOX_TIMEOUT_S,
    DEFAULT_WARMUP,
)
from .orchestration import run_benchmark_agentic, run_benchmark_orch
from .summary import CellSummaryAgentic
from .sync import (
    run_benchmark_agentic_sync,
    run_benchmark_orch_sync,
)

__all__ = [
    "CellSummaryAgentic",
    "run_benchmark_agentic",
    "run_benchmark_agentic_sync",
    "run_benchmark_orch_sync",
    "run_benchmark_orch",
    "DEFAULT_RUNS",
    "DEFAULT_WARMUP",
    "DEFAULT_MAX_DEBUG_ATTEMPTS",
    "DEFAULT_SANDBOX_TIMEOUT_S",
]
