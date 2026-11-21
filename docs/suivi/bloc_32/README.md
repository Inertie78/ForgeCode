# Bloc 32 — Évaluateur sémantique

**Statut** : à démarrer (après bloc 31)
**Objectif** : vérifier que le code fait **ce qui était demandé**, au-delà
des tests unitaires
**Durée estimée** : 20h (1 chantier)
**Dépendances** : bloc 31 (planificateur)

---

## Contexte

Les tests unitaires vérifient « ça compile et passe ». L'évaluateur
sémantique vérifie « ça fait ce qui était demandé ». C'est le second
LLM critique (adversarial) qui évalue le diff par rapport à la demande
initiale.

---

## Décisions actées

| # | Décision | Raison |
|---|----------|--------|
| 1 | Module `core/planning/semantic_evaluator.py` | Séparation |
| 2 | Second LLM avec prompt adversarial | Point de vue différent |
| 3 | Exécution d'exemples concrets si fournis | Vérification empirique |
| 4 | Rapport structuré : `{satisfied, reasons, tests_run}` | Itérable |
| 5 | Tests avec LLM mocké | Déterministe |

---

## Architecture cible

```
src/forgecode/core/planning/
├── semantic_evaluator.py     # NOUVEAU : SemanticEvaluator
└── evaluation.py             # NOUVEAU : EvaluationResult
```

### Structures

```python
@dataclass(frozen=True)
class EvaluationResult:
    satisfied: bool
    reasons: list[str]
    tests_run: list[str]        # exemples exécutés
    confidence: float           # 0.0 à 1.0

class SemanticEvaluator:
    def __init__(self, llm: LLM, prompt_manager: PromptManager)
    async def evaluate(objective: str, diff: str, tests_passed: bool) -> EvaluationResult
```

---

## Le chantier unique

| # | Chantier | Livrables | Durée |
|---|----------|-----------|-------|
| 1 | `EvaluationResult` + `SemanticEvaluator` | `evaluation.py`, `semantic_evaluator.py`, tests | 20h |

---

## Contraintes

- Rétrocompatibilité stricte
- Pre-commit 7/7
- Fichier > 500 LOC interdit
- Xenon : 0 bloc C
- Un chantier = un commit atomique
- Pas de LLM réel dans les tests

---

## Journal

Voir `journal.md`.
