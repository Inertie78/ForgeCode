# benchmarks/agentic/scorer.py

"""
Scorer du benchmark agentique (à venir).

Score le résultat final d'un workflow :
    - success_final : bool
    - score_code    : qualité du code final
    - score_tests   : qualité des tests
    - turns         : nombre d'itérations

Le scoring utilise :
    - exécution sandbox du code
    - ast.parse() pour valider la syntaxe
    - exécution des tests générés
"""

from __future__ import annotations

__all__: list[str] = []
