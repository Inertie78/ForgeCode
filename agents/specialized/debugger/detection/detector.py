# agents/specialized/debugger/detection/detector.py

from __future__ import annotations

from typing import Any

from .guards import check_blocking_signals
from .signals import detect_patch_signals


def is_patch_related_operation(ctx: Any) -> bool:
    """
    Détecte si l'opération en cours est liée à un patch.

    Ne PAS auto-approuver en cas de rejet de review ou d'erreur.

    Ordre :
        1. Vérifier les signaux bloquants (rejection, AST error)
        2. Si rien de bloquant, chercher les signaux patch
    """
    if check_blocking_signals(ctx):
        return False

    return detect_patch_signals(ctx)
