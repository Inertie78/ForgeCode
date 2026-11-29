# Bloc 34 — Journal

## Chronologie

| Date | Chantier | Statut | Notes |
|------|----------|--------|-------|
| — | 1. AutonomousLoop | **en cours** | Code + tests livrés |

## Décisions prises en cours de route

### D34.1-01 — `AutonomousLoop` = point d'entrée parallèle à `flow.py`

**Contexte** : `flow.py` fait déjà une boucle externe (`MAX_ITERATIONS=3`),
`autonomous_bridge.py` une boucle interne (`_MAX_REVISIONS=3`).

**Décision** : `AutonomousLoop.run()` appelle `run_iteration` N fois,
avec ses propres compteurs. `flow.py` reste inchangé.

**Justification** : rétrocompatibilité stricte (D28-bis), pas de duplication.

### D34.1-02 — Patch 2 lignes `autonomous_bridge.py`

**Contexte** : `AutonomousLoop` a besoin de `Plan`/`EvaluationResult`.

**Décision** : `meta["plan"] = plan` et `meta["evaluation"] = verdict`.

**Justification** : ajout à un dict mutable, pas de changement de contrat.

### D34.1-03 — Tokens : exact si `usage`, estimation sinon

**Contexte** : aucun compteur de tokens n'existe.

**Décision** : `meta["token_usage"]` prioritaire, sinon `len(text) // 4`.

**Justification** : un budget approximatif vaut mieux qu'un budget absent.

### D34.1-04 — `LoopResult.plan_history: tuple[Plan, ...]`

**Décision** : tuple (pas list). Cohérent avec `Plan.steps: tuple`.

### D34.1-05 — `_should_continue` keyword-only, pur

**Décision** : `(*, iteration, elapsed_seconds, tokens_used) -> bool`.

### D34.1-06 — `remember` uniquement si `evaluation.satisfied=True`

**Contexte** : D40 dit « `recall` sans filtre `outcome` ».

**Décision** : ne mémoriser que les succès, sinon `recall` pollué.

### D34.1-07 — Escalade objective-level ≠ plan-level

**Décision** : deux mécanismes distincts (bridge + loop).

### D34.1-08 — `remember(record: PlanRecord)` — pas de kwargs

**Contexte** : Pylance a révélé que j'avais inventé une signature
(`remember(objective=..., plan=..., outcome=..., workspace=..., evaluation=...)`).

**Décision** : construire un `PlanRecord` complet avant d'appeler `remember(record)`.

**Leçon D28-quater** : vérifier la signature d'un helper avant de l'appeler.

### D34.1-09 — `compute_fingerprint(workspace)` appelé par l'appelant

**Contexte** : D43 dit « `ProceduralMemory` ne calcule pas le fingerprint ».

**Décision** : `AutonomousLoop._remember_success` appelle `compute_fingerprint(workspace)`.

### D34.1-10 — `timestamp` via `now_utc_iso()`

**Décision** : import de `forgecode.memory.plan_record.now_utc_iso` (D34).

## Blocages rencontrés

(vide — Pylance warnings résolus via D34.1-08)

## Métriques

| Métrique | Valeur |
|----------|--------|
| Temps total | 34.1 : ~4h (analyse + code + tests) |
| LOC ajoutées | ~700 (2 sources + 1 test + patch bridge) |
| Tests ajoutés | 11 (5 unitaires + 6 E2E) |
| Commits | 1 (34.1) |
