# Bloc 34 — Boucle agent complète

**Statut** : à démarrer (après blocs 31, 32, 33)
**Objectif** : `while not satisfied: plan → act → evaluate`
**Durée estimée** : 25h (1 chantier)
**Dépendances** : blocs 31, 32, 33

---

## Contexte

Le bloc 34 est la **finalité de la Vague D** : une boucle de haut niveau
qui décide, évalue et itère. C'est ce qui transforme ForgeCode d'un
« agent qui exécute un plan fourni » en « agent qui décide, évalue et
itère ».

---

## Décisions actées

| # | Décision | Raison |
|---|----------|--------|
| 1 | Module `core/agent/autonomous_loop.py` | Séparation |
| 2 | Boucle : `objective → [plan → execute → evaluate] × N` | Cœur |
| 3 | Budget : temps / tokens / itérations | Anti-boucle infinie |
| 4 | Escalade : après K échecs → humain | Point de contrôle |
| 5 | Trace : chaque itération produit un log structuré | Audit |
| 6 | Pas de self-modification (bloc 28) | Hors scope |
| 7 | Tests E2E avec LLM mocké | Déterministe |

---

## Architecture cible

```
src/forgecode/core/agent/
├── __init__.py
└── autonomous_loop.py        # NOUVEAU : AutonomousLoop
```

### API

```python
class AutonomousLoop:
    def __init__(
        self,
        planner: AutonomousPlanner,
        evaluator: SemanticEvaluator,
        memory: ProceduralMemory,
        orchestrator: Orchestrator,
        budget: Budget,
    )
    async def run(objective: str, workspace: Path) -> LoopResult

@dataclass(frozen=True)
class Budget:
    max_iterations: int = 10
    max_seconds: int = 600
    max_tokens: int = 100_000

@dataclass(frozen=True)
class LoopResult:
    objective: str
    iterations: int
    final_satisfied: bool
    plan_history: list[Plan]
    evaluation_history: list[EvaluationResult]
    escalation_reason: str = ""
```

---

## Le chantier unique

| # | Chantier | Livrables | Durée |
|---|----------|-----------|-------|
| 1 | `AutonomousLoop` + `Budget` + `LoopResult` | `autonomous_loop.py`, tests E2E | 25h |

---

## Contraintes

- Rétrocompatibilité stricte
- Pre-commit 7/7
- Fichier > 500 LOC interdit
- Xenon : 0 bloc C
- Un chantier = un commit atomique
- Pas de LLM réel dans les tests
- **Pas de self-modification** (bloc 28)

---

## Journal

Voir `journal.md`.
