# Bloc 34 — Chantier 1 : `AutonomousLoop` + `Budget` + `LoopResult`

**Statut** : à démarrer
**Durée estimée** : 25h
**Dépendances** : blocs 31, 32, 33

---

## Objectif

Créer la boucle agent complète : objectif → plan → exécution →
évaluation → itération.

---

## Décisions actées

| # | Décision |
|---|----------|
| 1 | `Budget` : max_iterations=10, max_seconds=600, max_tokens=100_000 |
| 2 | `LoopResult` : objective, iterations, final_satisfied, plan_history, evaluation_history |
| 3 | Escalade après K=3 échecs consécutifs |
| 4 | Trace structurée par itération |
| 5 | Tests E2E avec LLM mocké |
| 6 | Pas de self-modification |

---

## Livrables

### Fichiers à créer

**`src/forgecode/core/agent/__init__.py`**

- Exporter `AutonomousLoop`, `Budget`, `LoopResult`

**`src/forgecode/core/agent/autonomous_loop.py`**

- `Budget` : dataclass frozen
- `LoopResult` : dataclass frozen
- `AutonomousLoop.__init__(planner, evaluator, memory, orchestrator, budget)`
- `AutonomousLoop.run(objective, workspace) -> LoopResult`
- `_should_continue(result, iteration, budget) -> bool`
- `_escalate(reason) -> LoopResult`
- `_trace(iteration, plan, evaluation) -> dict`

**`tests/core/agent/test_autonomous_loop.py`**

Tests E2E avec LLM mocké :

- Objectif simple → 1 itération, satisfait
- Objectif complexe → 2-3 itérations, satisfait
- Objectif impossible → escalade après K=3
- Budget dépassé (temps) → escalade
- Budget dépassé (itérations) → escalade
- Budget dépassé (tokens) → escalade
- Trace structurée par itération
- `plan_history` et `evaluation_history` cohérents
- Mémoire procédurale alimentée

---

## Fichiers dont j'ai besoin (inputs)

1. `src/forgecode/core/planning/autonomous_planner.py` (bloc 31)
2. `src/forgecode/core/planning/semantic_evaluator.py` (bloc 32)
3. `src/forgecode/core/memory/procedural.py` (bloc 33)
4. `src/forgecode/agents/orchestrator/` (API actuelle)

---

## Commit cible

```
feat(agent): add AutonomousLoop (plan → act → evaluate → iterate)
```

---

## Critères de validation

- [ ] `autonomous_loop.py` créé
- [ ] Boucle complète fonctionne
- [ ] Budget respecté (3 limites)
- [ ] Escalade après K=3
- [ ] Trace structurée
- [ ] Mémoire procédurale alimentée
- [ ] Tests E2E passent
- [ ] Pre-commit 7/7

---

## Journal

(vide)
