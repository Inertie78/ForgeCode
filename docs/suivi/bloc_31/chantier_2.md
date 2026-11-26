# Bloc 31 — Chantier 2 : `revise()` + intégration orchestrateur

**Statut** : ✅ terminé
**Durée estimée** : 10h
**Dépendances** : chantier 1

---

## Objectif

Ajouter la révision itérative : quand une étape échoue, le planificateur
révise le plan. Intégrer `AutonomousPlanner` dans l'orchestrateur actuel.

---

## Décisions actées

| # | Décision |
|---|----------|
| 1 | `revise(plan, failure) -> Plan` : prend le plan + l'échec, retourne un nouveau plan |
| 2 | Max 3 révisions par plan (éviter les boucles infinies) |
| 3 | Si 3 révisions échouent → `plan_is_complete=False` + escalade |
| 4 | L'orchestrateur actuel peut utiliser `AutonomousPlanner` en mode opt-in |
| 5 | Pas de changement de comportement par défaut |
| 6 | Tests d'intégration avec LLM mocké |

---

## Livrables

### Fichiers à créer

**`src/forgecode/core/planning/autonomous_planner.py`** (ajout)

- `AutonomousPlanner.revise(plan, failure) -> Plan`
- `_build_revision_prompt(plan, failure) -> str`
- `_max_revisions = 3`

**`src/forgecode/prompts/planning/AUTONOMOUS_REVISE.md`**

Prompt template :

- `{{PLAN}}` : plan actuel (JSON)
- `{{FAILURE}}` : message d'échec
- `{{REVISION_NUMBER}}` : 1, 2, ou 3

**`tests/core/planning/test_revise.py`**

Tests :

- `revise()` avec échec simple → plan ajusté
- `revise()` avec 3 échecs → `is_complete=False`
- `revise()` avec LLM qui renvoie un plan invalide → `PlanError`

**`tests/core/planning/test_integration_orchestrator.py`**

Tests d'intégration :

- L'orchestrateur peut utiliser `AutonomousPlanner` (opt-in)
- Le comportement par défaut ne change pas
- Le rollback fonctionne si le plan révisé échoue

### Fichiers à modifier

**`src/forgecode/agents/orchestrator/`**

- Ajouter un flag `use_autonomous_planner: bool = False`
- Si `True`, utiliser `AutonomousPlanner` au lieu du plan fourni
- Tests de non-régression

---

## Fichiers dont j'ai besoin (inputs)

1. `src/forgecode/agents/orchestrator/` (API actuelle)
2. `src/forgecode/agents/orchestrator/handler.py` (déjà vu au bloc 15)
3. `src/forgecode/agents/orchestrator/iteration.py` (déjà vu au bloc 15)

---

## Commit cible

```
feat(planning): add AutonomousPlanner.revise() and orchestrator integration
```

---

## Critères de validation

- [ ] `revise()` fonctionne
- [ ] 3 révisions max
- [ ] Orchestrateur opt-in fonctionne
- [ ] Comportement par défaut inchangé (0 régression)
- [ ] Tests passent
- [ ] Pre-commit 7/7

---

## Journal

- **2026-11-26** — Chantier 2 terminé.
  - `AutonomousPlanner.revise()` avec `revision_number` explicite
    (D7), garde-fou `>3` sans appel LLM.
  - Prompt `AUTONOMOUS_REVISE.md` (few-shot, refuse les plans
    identiques, escalade si impossible).
  - `AutonomousState.revision_count` séparé (D9).
  - `plan_to_dict` / `plan_from_dict` publics (D10).
  - Bridge `autonomous_bridge.py` + 3 lignes en tête de
    `run_iteration` (D11) — chemin par défaut inchangé.
  - 9 nouveaux tests (5 `test_revise.py` + 4
    `test_integration_orchestrator.py`).
  - Limite L3 documentée (pas de e2e vrai LLM).
  - Commit : `feat(planning): add AutonomousPlanner.revise() and
    orchestrator integration`.
