# Bloc 34 — Chantier 3 : point d'entrée prod `run_autonomous`

**Statut** : terminé (commit `<hash>`)
**Durée estimée** : 3h
**Dépendances** : 34.1 (terminé, `c0781e2`), 34.2 (terminé, `cf73424`)

---

## Objectif

Exposer `AgentOrchestrator.run_autonomous(objective, workspace, budget)`
comme point d'entrée public pour `AutonomousLoop` (bloc 34.1), et
câbler la CLI `forge chat --autonomous --recall` sur ce chemin.

C'est le **trou de câblage** identifié par l'audit de 34.2 :
`AutonomousLoop` n'est instancié que dans les tests, jamais en prod.
`build_autonomous_context` (requis par `AutonomousLoop.run`) n'existe
pas dans `AgentOrchestrator`. La CLI `forge chat` n'a pas de flag
`--autonomous` / `--recall`.

Ce chantier **ne touche pas** à `AutonomousLoop` (34.1), ni à
`AutonomousPlanner` / `ProceduralMemory` (34.2). Il ne fait que
le **câblage**.

---

## Décisions actées

| # | Décision |
|---|----------|
| 1 | `build_autonomous_context(objective) -> AgentContext` (méthode `AgentOrchestrator`) |
| 2 | `run_autonomous(objective, workspace, budget=None) -> LoopResult` (méthode `AgentOrchestrator`) |
| 3 | `evaluator=None` passé à `AutonomousLoop` (legacy D34.1-01, non utilisé) |
| 4 | `budget=None` → `Budget()` par défaut (10 iter, 600 s, 100k tokens) |
| 5 | Flags CLI `--autonomous` et `--recall` (opt-in, rétrocompat stricte) |
| 6 | Tests unitaires + smoke test CLI documenté |

---

## Livrables

### Fichiers à modifier

- `src/forgecode/agents/orchestrator/base.py` :
  - `build_autonomous_context(objective) -> AgentContext`
  - `run_autonomous(objective, workspace, budget=None) -> LoopResult`
- `src/forgecode/cli/chat.py` (ou équivalent) :
  - `@click.option("--autonomous/--no-autonomous", default=False)`
  - `@click.option("--recall/--no-recall", default=False)`
  - Routage : si `--autonomous` → `await orch.run_autonomous(...)`
- `src/forgecode/chat/runtime.py` (ou équivalent) :
  - Propager `use_autonomous_planner` et `enable_procedural_memory`
    dans `OrchestratorConfig`

### Fichiers à créer

- `tests/agents/orchestrator/test_run_autonomous.py` :
  - `run_autonomous` délègue à `AutonomousLoop`
  - `run_autonomous` rejette objective vide / workspace non-dir
  - `build_autonomous_context` retourne un `AgentContext` minimal
  - `enable_procedural_memory=True` propage bien `orch.procedural_memory`

---

## Détails d'implémentation

### `build_autonomous_context`

```python
def build_autonomous_context(self, objective: str) -> AgentContext:
    """Construit un contexte pour :class:`AutonomousLoop` (D34.3-01)."""
    return AgentContext(user_input=objective, data={})
