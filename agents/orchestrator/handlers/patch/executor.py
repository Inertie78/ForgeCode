# agents/orchestrator/handlers/patch/executor.py

"""
Exécution du pipeline PATCH.

Responsabilité unique : appeler le pipeline sous contrôle
du parallélisme.
"""

from __future__ import annotations

from typing import Any

from core.logger import LoggerManager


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
    Exécute le PatchPipeline.

    Args:
        orch: Orchestrateur (fournit run_controlled)
        pipeline: PatchPipeline à exécuter
        ctx: Contexte
        path: Chemin du fichier
        instructions: Instructions du patch

    Returns:
        PipelineResult avec result OU error
    """
    try:
        # ✅ Créer une coroutine "lazy" qui ne sera exécutée
        #    que si run_controlled l'attend réellement.
        #    Évite le warning "coroutine was never awaited"
        #    quand run_controlled est un mock qui n'attend pas.
        async def _run_pipeline():
            return await pipeline.run(
                ctx,
                path=path,
                args={"instructions": instructions},
            )

        result, patch_meta = await orch.run_controlled(
            _run_pipeline()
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
