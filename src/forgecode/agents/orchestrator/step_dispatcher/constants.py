# agents/orchestrator/step_dispatcher/constants.py

"""Constantes et types partagés du package step_dispatcher."""

from __future__ import annotations

from typing import Any, Awaitable, Callable

Handler = Callable[..., Awaitable[Any]]

# Mapping des step_types vers le nom d'attribut du handler
# dans le package step_dispatcher (résolution dynamique).
HANDLER_NAMES: dict[str, str] = {
    "analysis": "handle_analysis",
    "edit": "handle_edit",
    "read": "handle_read",
    "search": "handle_search",
    "list": "handle_list",
    "ast_edit": "handle_ast_edit",
    "test": "handle_test",
    "review": "handle_review_step",
    "command": "handle_command",
    "execute": "handle_command",  # alias historique
    "finish": "handle_finish",
}

__all__ = ["Handler", "HANDLER_NAMES"]
