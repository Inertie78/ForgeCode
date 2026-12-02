# Bloc 34 — Chantier 2 : `recall` dans le planner

**Statut** : terminé (commits `eedd308`, `2a14f6e`, `585be8a`, `205e227`)
**Durée estimée** : 8h
**Dépendances** : 34.1 (terminé, `c0781e2`)

---

## Objectif

Injecter les plans procéduraux similaires (`recall`) dans le prompt
de `AutonomousPlanner.plan()` pour bénéficier de l'expérience
accumulée par 34.1.

---

## Décisions actées (voir journal D34.2-01..07)

| # | Décision |
|---|----------|
| 1 | Section `SIMILAR_PLANS_BLOCK` dédiée dans `AUTONOMOUS_PLAN.md` (bloc tout-ou-rien) |
| 2 | `recall(objective, k=3, *, outcome: Literal["success","failure"] | None = None)` |
| 3 | `recall_k` configurable via `AutonomousPlanner.__init__(..., recall_k=3)` |
| 4 | Échec `recall` → dégradation silencieuse (log warning) |
| 5 | Tests : fake `ProceduralMemory` (unitaire) + fake LLM (capture prompt) |
| 6 | `AutonomousPlanner.__init__(..., memory=None)` — rétrocompatible |
| 7 | **Fix latent** : `recall` utilise `VectorStore.search` (pas `.query`) |

---

## Livrables

### Fichiers modifiés

- `src/forgecode/memory/procedural.py` : `recall(..., outcome=None)` + `build_default_procedural_memory()` + fix `.search`
- `src/forgecode/agents/orchestrator/config.py` : `procedural_memory` + `enable_procedural_memory`
- `src/forgecode/agents/orchestrator/components.py` : `_build_procedural_memory()`
- `src/forgecode/core/planning/autonomous_planner.py` : `memory` optionnel + `_build_similar_plans_block`
- `src/forgecode/prompts/planning/AUTONOMOUS_PLAN.md` : placeholder `{{SIMILAR_PLANS_BLOCK}}`
- `src/forgecode/agents/orchestrator/planner_flow/autonomous_bridge.py` : câblage `memory=orch.procedural_memory`
- `tests/agents/orchestrator/test_integration_orchestrator.py` : 2 lambdas adaptées (`**_kw`)

### Fichiers créés

- `tests/memory/conftest.py`
- `tests/memory/test_recall_outcome_filter.py`
- `tests/memory/test_procedural_factory.py`
- `tests/agents/orchestrator/test_components_procedural.py`
- `tests/core/planning/test_autonomous_planner_recall.py`

---

## Commits posés

| Hash | Message |
|------|---------|
| `eedd308` | `feat(memory): add outcome filter and default factory to procedural memory` |
| `2a14f6e` | `feat(orchestrator): add procedural memory to composition root` |
| `585be8a` | `feat(planning): render SIMILAR_PLANS section in AutonomousPlanner` |
| `205e227` | `feat(orchestrator): wire procedural memory into autonomous bridge` |

---

## Critères de validation

- [x] `recall(..., outcome=None)` rétrocompatible (17 tests bloc 33 verts)
- [x] Section `SIMILAR PLANS` injectée dans le prompt (unitaire + test statique)
- [x] `recall_k` configurable via `__init__`
- [x] Défaillance `recall` → warning + prompt sans section
- [x] `memory=None` → comportement 34.1 inchangé
- [x] `autonomous_bridge` propage `memory` (commit 4)
- [x] Composition root (pas singleton, pas de factory dans le bridge)
- [x] Opt-in explicite (SBERT ~400 MB)
- [x] Pre-commit 7/7, 3379 tests verts
- [x] **Bug latent D34.2-07 corrigé** (`VectorStore.search` vs `.query`)

---

## Journal

Voir `journal.md` (D34.2-01..07).
