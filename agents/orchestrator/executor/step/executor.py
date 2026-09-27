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
    """
    Exécute un step via le dispatcher.

    Séquence :
        1. Validation du format (step doit être un dict)
        2. Normalisation du type + stockage dans ctx
        3. Logging de l'état avant dispatch
        4. Stockage analysis (si step analysis)
        5. Pré-génération de patch (si step review)
        6. Dispatch effectif (délégué au dispatcher)
        7. Logging de l'état après dispatch

    Args:
        orch      : Orchestrateur
        dispatcher: StepDispatcher
        ctx       : Contexte de l'agent
        step      : Step à exécuter
        exec_ctx  : ExecutionContext

    Returns:
        Le résultat du dispatcher
    """
    if not isinstance(step, dict):
        raise TypeError("step must be a dict")

    step_type = _normalize_step_type(step)

    _store_last_step(step, ctx)
    _log_context_before(step_type, ctx)
    _handle_analysis_metadata(step_type, step, ctx)

    if step_type == STEP_TYPE_REVIEW:
        _pre_generate_patch(ctx)

    result = await _dispatch_step(
        orch,
        dispatcher,
        ctx,
        step,
        exec_ctx,
    )

    _log_patch_after(step_type, ctx)

    return result


__all__ = [
    "execute_step",
]
