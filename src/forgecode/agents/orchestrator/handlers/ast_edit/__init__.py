# agents/orchestrator/handlers/ast_edit/__init__.py

"""
Handler AST_EDIT - Module modulaire.

Ce package décompose le handler AST_EDIT en modules :
    - constants          : Constantes
    - error_builder      : JSON d'erreur
    - args_extractor     : Extraction + normalisation args
    - tool_provider      : Récupération du tool
    - executor           : Exécution
    - result_formatter   : Formatage principal
    - formatters/        : Formatters par opération
    - handler            : Orchestrateur principal

Usage:
    from forgecode.agents.orchestrator.handlers.ast_edit import handle_ast_edit
"""

from .handler import handle_ast_edit


__all__ = ["handle_ast_edit"]
