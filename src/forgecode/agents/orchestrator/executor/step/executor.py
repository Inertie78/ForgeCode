# agents/orchestrator/executor/step/executor.py

"""
Exécution d'un step via le dispatcher.

Responsabilité unique : orchestrer l'exécution d'un step en déléguant
chaque préoccupation à son module dédié :
    - step_type.py       : normalisation + stockage du step
    - logging.py         : logging avant/après + désérialisation
    - analysis.py        : stockage analysis
    - pre_generation.py  : pré-génération patch pour review
    - dispatch.py        : appel du dispatcher

API publique :
    - execute_step : point d'entrée principal (importé par fix_verifier,
      retry_loop, et step/__init__.py)
"""

from __future__ import annotations

from typing import Any

from .analysis import _handle_analysis_metadata
from .constants import STEP_TYPE_REVIEW
from .dispatch import _dispatch_step
from .logging import _log_context_before, _log_patch_after
from .pre_generation import _pre_generate_patch
from .step_type import _normalize_step_type, _store_last_step


# ---------------------------------------------------------------------------
# PUBLIC API
# ---------------------------------------------------------------------------


async def execute_step(
    orch: Any,
    dispatcher: Any,
    ctx: Any,
    step: dict[str, Any],
    exec_ctx: Any,
) -> Any:
    """Exécute un step via le dispatcher."""
    if not isinstance(step, dict):
        raise TypeError("step must be a dict")

    step_type = _normalize_step_type(step)

    _store_last_step(step, ctx)
    _log_context_before(step_type, ctx)
    _handle_analysis_metadata(step_type, step, ctx)

    if step_type == STEP_TYPE_REVIEW:
        # Determine the PREVIOUS step (not the current one, which is
        # the review). The previous step tells us whether the file
        # was deleted/created/edited, which drives pre-generation.
        previous_step = _get_previous_step(exec_ctx, step)
        _pre_generate_patch(ctx, previous_step)

    result = await _dispatch_step(
        orch,
        dispatcher,
        ctx,
        step,
        exec_ctx,
    )

    _log_patch_after(step_type, ctx)

    return result


def _get_previous_step(
    exec_ctx: Any,
    current_step: dict[str, Any],
) -> dict[str, Any] | None:
    """Return the step preceding `current_step` in the plan, or None.

    Returns None if:
    - exec_ctx or exec_ctx.plan is missing
    - current_step is not in the plan
    - current_step is the first step of the plan
    """
    plan = getattr(exec_ctx, "plan", None)
    if not isinstance(plan, dict):
        return None

    steps = plan.get("steps") or []
    if not isinstance(steps, list):
        return None

    for idx, candidate in enumerate(steps):
        if not isinstance(candidate, dict):
            continue
        # Identify by identity first (safest), then by content match
        if candidate is current_step:
            if idx == 0:
                return None
            prev = steps[idx - 1]
            return prev if isinstance(prev, dict) else None

    # Fallback: match by content (type + tool + path)
    current_key = (
        current_step.get("type"),
        current_step.get("tool"),
        current_step.get("path"),
    )
    for idx, candidate in enumerate(steps):
        if not isinstance(candidate, dict):
            continue
        candidate_key = (
            candidate.get("type"),
            candidate.get("tool"),
            candidate.get("path"),
        )
        if candidate_key == current_key:
            if idx == 0:
                return None
            prev = steps[idx - 1]
            return prev if isinstance(prev, dict) else None

    return None


__all__ = [
    "execute_step",
]
