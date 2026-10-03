# agents/orchestrator/handlers/__init__.py

from .analysis import handle_analysis
from .command import handle_command
from .edit import handle_edit
from .finish import handle_finish
from .patch import handle_patch
from .read import handle_read
from .test import handle_test

# Note : handle_review a été déplacé vers
# forgecode.agents.orchestrator.executor.review
# Voir handle_review_step et handle_review_result

__all__ = [
    "handle_analysis",
    "handle_command",
    "handle_edit",
    "handle_finish",
    "handle_patch",
    "handle_read",
    "handle_test",
]
