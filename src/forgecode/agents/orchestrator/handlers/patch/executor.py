# agents/orchestrator/handlers/patch/executor.py

"""
Exécution du pipeline PATCH.

RESPONSABILITÉ UNIQUE
---------------------
Appeler `pipeline.run(...)` et convertir le résultat en
`PipelineResult` normalisé.

RÈGLE DE PARALLÉLISME (CRITIQUE)
--------------------------------
Le sémaphore `orch.parallel_semaphore` est acquis par le
dispatcher, à un SEUL endroit de la pile d'appel :

    step_dispatcher.generic.dispatch_handler
        → step_dispatcher.runner.run_controlled
            → orch.run_controlled
                → async with orch.parallel_semaphore: ...

Aucun descendant du handler PATCH (ce module inclus) NE DOIT
rappeler `orch.run_controlled()`. Sinon : DEADLOCK quand
`max_parallel_agents == 1`, car `asyncio.Semaphore` n'est PAS
réentrant.

Voir la docstring de `StepDispatcher` pour la règle complète.
"""

from __future__ import annotations

from typing import Any

from forgecode.core.logger import LoggerManager


logger = LoggerManager.get_logger(__name__)


# ---------------------------------------------------------------------------
# RESULT TYPE
# ---------------------------------------------------------------------------

class PipelineResult:
    """Résultat de l'exécution du pipeline."""

    def __init__(
        self,
        result: Any = None,
        meta: dict[str, Any] | None = None,
        error: str | None = None,
    ) -> None:
        self.result = result
        self.meta = meta or {}
        self.error = error

    @property
    def ok(self) -> bool:
        return self.error is None


# ---------------------------------------------------------------------------
# PUBLIC API
# ---------------------------------------------------------------------------

async def execute_patch_pipeline(
    orch: Any,
    pipeline: Any,
    ctx: Any,
    path: str,
    instructions: str,
) -> PipelineResult:
    """
    Exécute le PatchPipeline SANS ré-acquérir le sémaphore.

    Le contrôle du parallélisme a déjà été effectué en amont
    par `dispatch_handler → run_controlled → orch.run_controlled`
    (ou par `dispatch_edit → run_controlled → ...`).

    Le paramètre `orch` est conservé pour compatibilité de
    signature mais n'est PAS utilisé pour l'acquisition du
    sémaphore.

    Args:
        orch: Orchestrateur (non utilisé pour le parallélisme).
        pipeline: PatchPipeline à exécuter.
        ctx: Contexte de l'agent.
        path: Chemin du fichier à patcher.
        instructions: Instructions du patch.

    Returns:
        PipelineResult avec `result` + `meta` OU `error`.
    """
    try:
        # ------------------------------------------------------------------
        # Appel DIRECT — pas de orch.run_controlled() ici.
        # Le sémaphore est DÉJÀ tenu par le dispatcher.
        # ------------------------------------------------------------------
        result, patch_meta = await pipeline.run(
            ctx,
            path=path,
            args={"instructions": instructions},
        )

        return PipelineResult(
            result=result,
            meta=patch_meta or {},
        )

    except Exception as exc:
        logger.exception(
            "💥 [PATCH HANDLER] Pipeline crashed: %s",
            exc,
        )
        return PipelineResult(error=str(exc))
