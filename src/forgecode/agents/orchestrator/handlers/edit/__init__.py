# agents/orchestrator/handlers/edit/__init__.py

"""
Handler EDIT - Module modulaire.

Ce package décompose le handler EDIT en :
    - constants          : Constantes
    - errors             : Types d'erreur
    - error_builder      : JSON d'erreur
    - registry           : Registre des handlers
    - dispatcher         : Dispatcher
    - handler            : Point d'entrée
    - tools/             : Handlers spécialisés

Usage:
    from forgecode.agents.orchestrator.handlers.edit import handle_edit
"""

from .handler import handle_edit


__all__ = ["handle_edit"]
