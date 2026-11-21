# Bloc 33 — Mémoire procédurale

**Statut** : à démarrer (après bloc 31)
**Objectif** : mémoriser les **plans** qui ont réussi pour les réutiliser
**Durée estimée** : 15h (1 chantier)
**Dépendances** : bloc 7 (RAG factuel), bloc 31 (planificateur)

---

## Contexte

Le bloc 7 stocke des **faits** (docs, code lu). Le bloc 33 stocke des
**procédures** (comment faire X). Vocabulaires distincts.

Quand un plan réussit, on le stocke. Quand un objectif similaire revient,
on propose le plan mémorisé comme point de départ.

---

## Décisions actées

| # | Décision | Raison |
|---|----------|--------|
| 1 | Module `core/memory/procedural.py` | Séparation |
| 2 | Collection ChromaDB dédiée `procedural_plans` | Pas de mélange avec `facts` |
| 3 | `PlanRecord` : objectif, plan, fichiers touchés, outcome, fingerprint | Traçabilité |
| 4 | Recherche par similarité (SBERT) | Réutilisation |
| 5 | Feedback loop : les échecs sont aussi mémorisés | Anti-patterns |
| 6 | Tests avec ChromaDB mocké | Déterministe |

---

## Architecture cible

```
src/forgecode/core/memory/
├── procedural.py             # NOUVEAU : ProceduralMemory
└── plan_record.py            # NOUVEAU : PlanRecord
```

### Structures

```python
@dataclass(frozen=True)
class PlanRecord:
    objective: str
    plan: Plan
    files_touched: list[str]
    outcome: str                # "success" | "failure"
    project_fingerprint: str    # hash du projet au moment du plan
    timestamp: str
    failure_reason: str = ""

class ProceduralMemory:
    def __init__(self, store: VectorStore)
    async def remember(record: PlanRecord) -> None
    async def recall(objective: str, k: int = 3) -> list[PlanRecord]
    async def forget(record_id: str) -> None
```

---

## Le chantier unique

| # | Chantier | Livrables | Durée |
|---|----------|-----------|-------|
| 1 | `PlanRecord` + `ProceduralMemory` | `plan_record.py`, `procedural.py`, tests | 15h |

---

## Contraintes

- Rétrocompatibilité stricte (le bloc 7 ne change pas)
- Pre-commit 7/7
- Fichier > 500 LOC interdit
- Xenon : 0 bloc C
- Un chantier = un commit atomique
- Tests avec ChromaDB mocké

---

## Journal

Voir `journal.md`.
