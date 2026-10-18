# agents/orchestrator/step_dispatcher/__init__.py

"""
Package step_dispatcher — routage des steps vers leurs handlers.

Le StepDispatcher est le point unique de contrôle du parallélisme
pour l'exécution des handlers.
"""

from .dispatcher import StepDispatcher

# Compat : les tests et monkeypatches historiques accèdent aux handlers
# via `agents.orchestrator.step_dispatcher.<handler>`. On les ré-exporte
# ici pour préserver cette API.
from ..handlers.analysis.handler import handle_analysis
from ..handlers.edit import handle_edit
from ..handlers.patch import handle_patch
from ..handlers.read import handle_read
from ..handlers.search import handle_search
from ..handlers.test import handle_test
from ..executor.review.handler import handle_review_step
from ..handlers.command import handle_command
from ..handlers.finish import handle_finish
from ..handlers.list import handle_list
from ..handlers.ast_edit import handle_ast_edit

__all__ = [
    "StepDispatcher",
    # Compat: handlers réexportés pour les tests et monkeypatches
    "handle_analysis",
    "handle_edit",
    "handle_patch",
    "handle_read",
    "handle_search",
    "handle_test",
    "handle_review_step",
    "handle_command",
    "handle_finish",
    "handle_list",
    "handle_ast_edit",
]
