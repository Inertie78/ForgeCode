# benchmarks/agentic/workflow_orch/scoring_helpers.py

"""Scoring helpers for the orchestrated workflow.

Extracted from `runner.py` to keep the entry point under the Pylint
thresholds (R0912, R0914).
"""

from __future__ import annotations

from pathlib import Path
from typing import Any, Optional

from forgecode.benchmarks.agentic.scorer import (
    WorkflowScore,
    WorkflowStep,
    score_workflow,
)
from forgecode.benchmarks.agentic.workflow_llm import WorkflowResult

from .quality_measure import build_quality_metrics, measure_quality


def score_and_finalize(
    steps: list[WorkflowStep],
    task: dict[str, Any],
    tests: str,
    meta_agents: dict[str, Any],
    quality_dict: Optional[dict[str, Any]] = None,
) -> WorkflowScore:
    """Score the workflow with the required metadata.

    #31-bis : injects `_quality_metrics` if provided, activating the
    QUALITY dimension (25% opt-in).
    """
    task_for_score = dict(task)
    task_for_score["_generated_tests"] = tests
    task_for_score["_reviewer_verdict"] = None
    task_for_score["_meta_agents"] = meta_agents
    if quality_dict is not None:
        task_for_score["_quality_metrics"] = quality_dict
    return score_workflow(steps, task_for_score)


async def finalize_with_quality(
    steps: list[WorkflowStep],
    task: dict[str, Any],
    tests: str,
    meta_agents: dict[str, Any],
    tools: Any,
    workspace: Path,
    quality_files: list[str],
    quality_before: Any,
) -> WorkflowScore:
    """Measure quality AFTER, inject it, and score the workflow.

    Extracted from `runner.py` (R0912): this block was duplicated on
    the error path and the normal path.
    """
    quality_after = await measure_quality(tools, workspace, quality_files)
    quality_dict = build_quality_metrics(quality_before, quality_after)
    return score_and_finalize(
        steps, task, tests, meta_agents, quality_dict=quality_dict,
    )


async def handle_no_code_error(
    task_id: str,
    steps: list[WorkflowStep],
    error: str,
    task: dict[str, Any],
    tools: Any,
    workspace: Path,
    quality_files: list[str],
    quality_before: Any,
    meta_agents: dict[str, Any],
) -> WorkflowResult:
    """Finalize a run that produced no usable code.

    Extracted from `runner.py` (R0912): the error path duplicated the
    quality-measurement logic. `meta_agents` is passed explicitly so
    the caller's instrumentation is preserved.
    """
    score = await finalize_with_quality(
        steps, task, "", meta_agents,
        tools, workspace, quality_files, quality_before,
    )
    return WorkflowResult(
        task_id=task_id, score=score, steps=steps, error=error,
    )


__all__ = [
    "score_and_finalize",
    "finalize_with_quality",
    "handle_no_code_error",
]
