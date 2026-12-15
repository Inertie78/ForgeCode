# agents/specialized/reviewer/ast_checks/__init__.py

"""
Vérifications AST déterministes pour le ReviewerAgent.

Ces checks sont exécutés AVANT l'auto-approve et AVANT le LLM,
car ils sont la seule source de vérité pour les bugs de type
"missing import" que le LLM ne détecte pas de manière fiable.
"""

from .imports import check_missing_imports

__all__ = ["check_missing_imports"]
