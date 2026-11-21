# Bloc 31 — Chantier 1 : `Plan`, `PlanStep`, `AutonomousPlanner.plan()`

**Statut** : à démarrer
**Durée estimée** : 10h
**Dépendances** : aucune (démarrage du bloc 31)

---

## Objectif

Créer les structures `Plan` et `PlanStep`, et la méthode `plan()` qui
transforme un objectif en plan structuré.

---

## Décisions actées

| # | Décision |
|---|----------|
| 1 | `Plan` et `PlanStep` sont des dataclasses frozen |
| 2 | Le plan est validé (pas de cycle dans `depends_on`, étapes non vides) |
| 3 | Le planificateur utilise `PromptManager` + un prompt dédié |
| 4 | Le planificateur utilise `ProjectIndexer` pour le ciblage |
| 5 | `is_complete=False` si le planificateur est incertain |
| 6 | Max 10 étapes par plan |
| 7 | Tests avec LLM mocké |

---

## Livrables

### Fichiers à créer

**`src/forgecode/core/planning/__init__.py`**

- Exporter `Plan`, `PlanStep`, `AutonomousPlanner`

**`src/forgecode/core/planning/plan.py`**

Contenu :

- `PlanStep` : dataclass frozen
- `Plan` : dataclass frozen
- `validate_plan(plan) -> None` : lève `PlanError` si invalide
- `PlanError(ForgeCodeError)` : exception

**`src/forgecode/core/planning/autonomous_planner.py`**

Contenu :

- `AutonomousPlanner.__init__(llm, indexer, prompt_manager)`
- `AutonomousPlanner.plan(objective, workspace) -> Plan`
- `_build_prompt(objective, project_summary) -> str`
- `_parse_llm_response(raw) -> Plan`
- `_target_files(plan, indexer) -> Plan` (enrichit les étapes avec les fichiers)

**`src/forgecode/prompts/planning/AUTONOMOUS_PLAN.md`**

Prompt template avec variables :

- `{{OBJECTIVE}}` : objectif utilisateur
- `{{PROJECT_SUMMARY}}` : résumé de l'indexer
- `{{MAX_STEPS}}` : 10
- `{{SCHEMA}}` : schéma JSON attendu

**`tests/core/planning/test_plan.py`**

Tests :

- `PlanStep` et `Plan` créés valides
- `validate_plan` rejette les cycles
- `validate_plan` rejette les étapes vides
- `validate_plan` rejette > 10 étapes

**`tests/core/planning/test_autonomous_planner.py`**

Tests avec LLM mocké :

- `plan()` retourne un `Plan` valide
- `plan()` avec objectif simple → 1-3 étapes
- `plan()` avec objectif complexe → 5-10 étapes
- `plan()` avec LLM qui renvoie `is_complete=False` → propagé
- `plan()` avec réponse LLM invalide → `PlanError`
- `plan()` enrichit les étapes avec les fichiers de l'indexer

### Fichiers à modifier

Aucun (le bloc 31 est additif).

---

## Fichiers dont j'ai besoin (inputs)

1. `src/forgecode/core/indexer/__init__.py` (API `ProjectIndexer`)
2. `src/forgecode/prompts/__init__.py` (API `PromptManager`)
3. `src/forgecode/llm/__init__.py` (API `LLM`)
4. `src/forgecode/core/exceptions.py` (déjà lu)
5. Un exemple de prompt existant dans `src/forgecode/prompts/react/agents/planner/system.md`

---

## Commit cible

```
feat(planning): add Plan, PlanStep and AutonomousPlanner.plan()
```

---

## Critères de validation

- [ ] `plan.py` créé
- [ ] `autonomous_planner.py` créé
- [ ] Prompt `AUTONOMOUS_PLAN.md` créé
- [ ] `plan()` retourne un `Plan` valide
- [ ] `is_complete=False` propagé
- [ ] Tests passent (LLM mocké)
- [ ] Pre-commit 7/7

---

## Journal

(vide)
