# core/agent/__init__.py

"""Agent loop package — boucle agent complète (bloc 34).

Ce module expose les composants de la boucle agent de haut niveau :
``AutonomousLoop`` (orchestrateur objective-level), ``Budget`` (limites
anti-boucle-infinie) et ``LoopResult`` (résultat immuable).

Voir : ``docs/suivi/bloc_34/chantier_1.md``
"""

from forgecode.core.agent.autonomous_loop import (
    AutonomousLoop,
    Budget,
    LoopResult,
)

__all__ = ["AutonomousLoop", "Budget", "LoopResult"]
