# agents/orchestrator/step_dispatcher/dispatcher.py

"""Façade StepDispatcher — orchestration du routage des steps."""

from __future__ import annotations

import sys
from typing import Any

from forgecode.core.logger import LoggerManager

from .ast_edit import dispatch_ast_edit
from .constants import HANDLER_NAMES, Handler
from .edit import dispatch_edit
from .errors import result_is_error
from .generic import dispatch_handler
from .unknown import unknown_step


class StepDispatcher:
    """
    Route un step vers son handler approprié.

    Le StepDispatcher est le point unique de contrôle du
    parallélisme pour l'exécution des handlers.

    IMPORTANT :
        Les handlers ne doivent PAS appeler eux-mêmes
        orch.run_controlled().

        Le dispatcher possède cette responsabilité afin
        d'éviter les acquisitions imbriquées du même
        sémaphore et les deadlocks lorsque
        max_parallel_agents == 1.
    """

    def __init__(self) -> None:
        # Résolution dynamique des handlers depuis le package
        # step_dispatcher (permet les monkeypatches des tests qui
        # patchent agents.orchestrator.step_dispatcher.<handler>).
        #
        # On utilise sys.modules[__package__] plutôt qu'un import
        # direct pour éviter un import circulaire : le package
        # __init__.py importe ce module, donc importer le package
        # depuis ici donnerait une version partiellement initialisée.
        if __package__ is None:
            raise RuntimeError(
                "StepDispatcher must be imported as part of "
                "the step_dispatcher package."
            )

        pkg = sys.modules[__package__]
        self._handlers: dict[str, Handler] = {
            step_type: getattr(pkg, attr_name)
            for step_type, attr_name in HANDLER_NAMES.items()
        }
        self.logger = LoggerManager.get_logger(self.__class__.__name__)

    # ------------------------------------------------------------------
    # DISPATCH
    # ------------------------------------------------------------------

    async def dispatch(
        self,
        orch: Any,
        ctx: Any,
        step: Any,
        meta: dict[str, Any],
        exec_ctx: Any,
    ) -> Any:
        """
        Route un step vers son handler.

        Le dispatcher ne génère jamais de plan.
        Il exécute uniquement le step qui lui est fourni.
        """
        self.logger.info(f"🔍 [DISPATCHER] step: {step}")
        self.logger.info(f"🔍 [DISPATCHER] step type: {type(step)}")

        if not isinstance(step, dict):
            from .runner import set_last_result

            return set_last_result(
                ctx,
                {
                    "success": False,
                    "error": "Invalid step format",
                    "error_type": "invalid_step",
                },
            )

        raw_step_type = step.get("type")

        if not isinstance(raw_step_type, str):
            return unknown_step(
                meta,
                None if raw_step_type is None else str(raw_step_type),
            )

        step_type = raw_step_type.strip().lower()

        if not step_type:
            return unknown_step(meta, "")

        # AST EDIT
        if step_type == "ast_edit":
            return await dispatch_ast_edit(orch, ctx, step, self.logger)

        # EDIT
        if step_type == "edit":
            return await dispatch_edit(orch, ctx, step, meta, exec_ctx)

        # GENERIC HANDLER
        handler = self._handlers.get(step_type)

        if handler is not None:
            return await dispatch_handler(orch, ctx, step, meta, handler, exec_ctx)

        # UNKNOWN
        return unknown_step(meta, step_type)

    # ------------------------------------------------------------------
    # COMPAT API (méthodes privées historiques)
    # ------------------------------------------------------------------

    @staticmethod
    def _result_is_error(result: Any) -> bool:
        """Compat : délègue à errors.result_is_error."""
        return result_is_error(result)


__all__ = ["StepDispatcher"]
