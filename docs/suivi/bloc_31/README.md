# Bloc 31 — Planificateur autonome

**Statut** : à démarrer
**Objectif** : décomposer un objectif de haut niveau en tâches atomiques
exécutables par l'orchestrateur actuel
**Durée estimée** : 20h (2 chantiers)
**Dépendances** : blocs 1–30 (Vague A + B complètes), bloc 9 (Prompt System)

---

## Contexte

Aujourd'hui, ForgeCode exécute un plan **fourni** (par un humain ou par
le PlannerAgent du bloc 4). La Vague D vise à lui faire **décider** le plan.

Le bloc 31 est la **première brique** : un planificateur qui prend un
objectif (« ajoute une commande `forge export` ») et produit un plan
structuré, avec :

- **Décomposition itérative** : le plan initial est révisé après chaque échec
- **Ciblage** par l'indexer (bloc 8) : fichiers/symboles précis
- **Arrêt explicite** : le planificateur doit savoir dire « je ne sais pas »
  et demander de l'aide humaine plutôt qu'inventer

---

## Décisions actées

| # | Décision | Raison |
|---|----------|--------|
| 1 | Module `core/planning/autonomous_planner.py` | Séparation des responsabilités |
| 2 | Utilise `PromptManager` (bloc 9) | Cohérence avec l'existant |
| 3 | Utilise `ProjectIndexer` (bloc 8) | Ciblage précis |
| 4 | Plan structuré : `list[PlanStep]` | Exécutable par l'orchestrateur |
| 5 | Budget : max 10 étapes par plan | Éviter les plans monstrueux |
| 6 | Arrêt explicite : `plan_is_complete=False` si incertain | Sécurité |
| 7 | Pas de LLM dans les tests (mocks) | Déterministe |

---

## Architecture cible

```
src/forgecode/core/planning/
├── __init__.py
├── autonomous_planner.py     # NOUVEAU : AutonomousPlanner
├── plan.py                   # NOUVEAU : PlanStep, Plan
└── (plus tard) evaluator.py  # bloc 32
```

### Structures

```python
@dataclass(frozen=True)
class PlanStep:
    id: int
    description: str
    files: list[str]           # chemins relatifs au workspace
    symbols: list[str]         # noms de fonctions/classes
    depends_on: list[int]      # ids des étapes précédentes
    success_criteria: str      # comment vérifier que c'est fait

@dataclass(frozen=True)
class Plan:
    objective: str
    steps: list[PlanStep]
    is_complete: bool          # False si le planificateur est incertain
    rationale: str             # pourquoi ce plan
```

### API

```python
class AutonomousPlanner:
    def __init__(self, llm: LLM, indexer: ProjectIndexer, prompt_manager: PromptManager)
    async def plan(self, objective: str, workspace: Path) -> Plan
    async def revise(self, plan: Plan, failure: str) -> Plan
```

---

## Les 2 chantiers

| # | Chantier | Livrables | Durée |
|---|----------|-----------|-------|
| 1 | `Plan` + `PlanStep` + `AutonomousPlanner.plan()` | `plan.py`, `autonomous_planner.py`, tests | 10h |
| 2 | `AutonomousPlanner.revise()` + intégration orchestrateur | `revise()`, tests d'intégration | 10h |

Ordre validé : 1 → 2.

---

## Contraintes

- Rétrocompatibilité stricte (l'orchestrateur actuel ne change pas)
- Pre-commit 7/7 à chaque commit
- Fichier > 500 LOC interdit
- Xenon : 0 bloc C
- Un chantier = un commit atomique
- Pas de LLM réel dans les tests (mocks uniquement)

---

## Journal

Voir `journal.md`.
