# benchmarks/agentic/harness/sync.py

"""Wrappers synchrones du harness."""

from __future__ import annotations

import asyncio
from typing import Any

from .orchestration import run_benchmark_agentic, run_benchmark_orch
from .summary import CellSummaryAgentic


def run_benchmark_agentic_sync(
    **kwargs: Any,
) -> list[CellSummaryAgentic]:
    """Wrapper synchrone (usage depuis script)."""
    return asyncio.run(run_benchmark_agentic(**kwargs))


def run_benchmark_orch_sync(
    **kwargs: Any,
) -> list[CellSummaryAgentic]:
    """Wrapper synchrone (mode orch)."""
    return asyncio.run(run_benchmark_orch(**kwargs))
