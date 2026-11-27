# Bloc 33 — Journal

Ce fichier trace l'avancement, les décisions en cours de route et
les blocages du bloc 33.

---

## Chronologie

| Date | Chantier | Statut | Notes |
|------|----------|--------|-------|
| — | 1. ProceduralMemory | à démarrer | — |

---

## Décisions prises en cours de route

### D28 — Un test qui patche une dépendance doit patcher **toutes** ses dépendances

**Motivation** : `test_escalation_after_three_revisions` définissait un
`FakePlanner` mais **ne l'injectait pas** dans `bridge_mod.AutonomousPlanner`.
Résultat : le **vrai** `AutonomousPlanner(orch.llm)` était instancié,
et `planner.plan(...)` faisait `await self._llm.complete(...)` sur un
`MagicMock` → `TypeError: object MagicMock can't be used in 'await'
expression` → catché par le `except (PlanError, Exception)` de
`run_autonomous_iteration` → escalade `planning_failed` avec un message
**trompeur**.

**Décision / leçon** :

1. **Un test qui drivent `run_autonomous_iteration` doit patcher
   `AutonomousPlanner` ET `SemanticEvaluator`** (et `execute_plan`,
   `handle_execution_result`, `prepare_plan`, etc.). La liste complète
   est dans la docstring du module `autonomous_bridge.py`.
2. **Le `except (PlanError, Exception)` du bridge masque les erreurs
   de type** derrière `planning_failed`. C'est voulu (toute erreur de
   planning est terminale) mais dangereux pour le debug. Quand un test
   escalade `planning_failed` **sans raison apparente**, vérifier que
   **tous** les patches sont en place.
3. **Un patch de test qui référence un helper doit livrer le helper**
   (leçon antérieure, conservée) — `_ApprovingEvaluator` doit être
   défini au niveau module.

---

## Blocages rencontrés

(vide)

---

## Métriques

| Métrique | Valeur |
|----------|--------|
| Temps total | — |
| LOC ajoutées | — |
| Tests ajoutés | — |
| Commits | — |
