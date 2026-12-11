# Bloc 34 — Journal

## Chronologie

| Date | Chantier | Statut | Notes |
|------|----------|--------|-------|
| — | 1. AutonomousLoop | **en cours** | Code + tests livrés |

## Décisions prises en cours de route

## Décisions 34.3

### D34.3-01 — `build_autonomous_context`

**Contexte** : `AutonomousLoop.run` (34.1) appelle `self._orchestrator.build_autonomous_context(objective)`, mais cette méthode **n'existe pas** dans `AgentOrchestrator`. C'est le trou de câblage qui empêchait `AutonomousLoop` de tourner en prod (audit 34.2).

**Décision** : `build_autonomous_context(objective) -> AgentContext` retourne un contexte minimal (`user_input=objective`, `history=[]`, `workspace_root=self.config.workspace_root`, `metadata={}`), consommable par `autonomous_bridge.run_autonomous_iteration` via `ctx.user_input`.

**Rationale** : le contexte autonome n'a pas besoin des tools ni de la mémoire court-terme du contexte ReAct. Un `AgentContext` minimal suffit et évite de charger 35 tools inutilement.

### D34.3-02 — `run_autonomous` comme point d'entrée prod

**Décision** : `AgentOrchestrator.run_autonomous(objective, workspace, budget=None) -> LoopResult` instancie `AutonomousPlanner` (avec `memory=self.components.procedural_memory`), `AutonomousLoop` (avec `evaluator=None` — legacy D34.1-01), et exécute.

**Rationale** : un seul point d'entrée public, testable, qui reproduit exactement le câblage attendu. La CLI `forge chat --autonomous` et les futurs benchmarks passeront par lui.

**Rétrocompat** : `run_autonomous` est une **nouvelle** méthode. `handle` / `handle_with_meta` (ReAct classique) restent inchangés.

### D34.3-03 — Flags CLI `--autonomous` / `--recall`

**Décision** : `forge chat --autonomous` active `run_autonomous` ; `--recall` active `enable_procedural_memory=True`. Les deux sont opt-in (`default=False`), rétrocompat stricte.

**Rationale** : SBERT ~400 MB, opt-in explicite (D34.2-03). `--auto` (ReAct) et `--autonomous` (AutonomousLoop) sont distincts : le premier utilise `flow.py`, le second `run_autonomous`. On peut les combiner pour tester les deux chemins.

### D34.3-04 — `AgentContext` a 4 champs requis

**Contexte** : `AgentContext(user_input=..., data={})` a échoué au premier essai (Pylance). `AgentContext` est un `@dataclass` avec `user_input`, `history`, `workspace_root`, `metadata` **requis**.

**Décision** : `build_autonomous_context` remplit les 4 champs requis (`history=[]`, `workspace_root=self.config.workspace_root`, `metadata={}`), et laisse `data` à son `default_factory=dict`.

**Leçon** : vérifier la signature d'un dataclass avant de l'instancier (D28-quater, 3e occurrence sur ce bloc).

## Métriques 34.3

| Métrique | Valeur |
|----------|--------|
| Commits | 1 (`feat(orchestrator): expose run_autonomous entry point (34.3)`) |
| Fichiers sources modifiés | 2 (`base.py`, `cli/commands/chat.py`) |
| Fichiers sources créés | 0 |
| Tests ajoutés | 6 (`test_run_autonomous.py`) |
| LOC ajoutées | ~200 (sources + tests) |
| Smoke test | `forge chat --autonomous --recall -p "..."` |

## Décisions 34.2

### D34.2-01 — `SIMILAR_PLANS_BLOCK` tout-ou-rien

**Contexte** : le brief 34.2 disait `prompts/planning/AUTONOMOUS_PLAN.md`
et `{SIMILAR_PLANS}`.

**Correction** : chemin réel `src/forgecode/prompts/planning/AUTONOMOUS_PLAN.md`,
placeholder `{{SIMILAR_PLANS_BLOCK}}` (double accolades, cohérent avec
`{{OBJECTIVE}}`/`{{MAX_STEPS}}`/`{{SCHEMA}}`).

**Décision** : placeholder unique portant l'en-tête + les entrées.
Si `records == []`, bloc = `""` → section absente du prompt.
Test statique `test_autonomous_plan_template_has_similar_plans_placeholder`
garde le template et le code Python synchronisés.

### D34.2-02 — `recall(..., *, outcome=None)`

**Contexte** : brief disait `outcome=None` optionnel ; journal D30 dit
`Outcome = Literal["success", "failure"]` (pas `"satisfied"`).

**Décision** : `async def recall(self, objective, k=3, *, outcome:
Outcome | None = None)`. `k` reste positionnel (rétrocompat). Filtre
**après** tri de similarité, **avant** troncature à `k` (sinon `k`
imprévisible). `over_fetch = k` si `outcome=None` (rétrocompat 34.1),
`k*3` sinon. Test `test_recall_outcome_none_preserves_legacy_query_size`
prouve que `n_results=k` quand `outcome=None`.

### D34.2-03 — Composition root, pas singleton

**Contexte** : `ProceduralMemory` n'est instanciée nulle part en prod.
`orch.memory` = `ShortTermMemory` (bloc 4). Le bridge n'a aucun `memory`
dans son scope.

**Options étudiées** :
1. Statu quo (`memory=None` partout) → 34.2 code mort en prod. Rejeté.
2. Singleton lazy dans le bridge → état global mutable, chargement SBERT
   dans le chemin critique, non-testable proprement. Rejeté.
3. **Composition root (`components.py`) + opt-in explicite**. Retenu.

**Décision** : `OrchestratorConfig.procedural_memory` (injection) +
`enable_procedural_memory=False` (opt-in, SBERT ~400 MB) +
`_build_procedural_memory()` dans `components.py` +
`build_default_procedural_memory()` factory dans `procedural.py` +
`autonomous_bridge` lit `orch.procedural_memory`.

**Rationale** : scoping par orchestrateur (pas de fuite entre workspaces),
bootstrap au démarrage (pas dans la boucle agent), testable par injection
config, rétrocompat 100 % (flag off par défaut).

### D34.2-04 — Dégradation silencieuse dans le planner

**Décision** : `except Exception` + `logger.warning`, `records = []` dans
`_build_similar_plans_block`. Le bridge ne catch pas : `orch.procedural_memory`
est déjà `None` si la factory a échoué (commit 2).

### D34.2-05 — Tests

**Décision** : Fake `ProceduralMemory` (async `recall`) + `FakeLLM`
(capture `build_request` arg). 4 tests recall + 2 tests factory +
4 tests components + 7 tests planner + 1 E2E bridge (adapté en `**_kw`).
Pas de LLM réel.

### D34.2-06 — Keyword-only, rétrocompat

**Décision** : `memory` + `recall_k` keyword-only dans
`AutonomousPlanner.__init__`. 7 sites d'appel existants (tous
positionnels à 1 arg) inchangés. Alias `memory` conservé sur
`components` (D28-bis).

### D34.2-07 — Fix latent : `VectorStore.search` (pas `.query`)

**Contexte** : le code de `recall` (bloc 33) appelait
`self._store.query(...)`. Or `VectorStore` (bloc 7) expose `search`,
pas `query`. Le bug n'était pas détecté car les fakes de test exposaient
`query` (duck typing non vérifié par Pylance).

**Décision** : remplacer `self._store.query(vectors[0], n_results=k)`
par `self._store.search(vectors[0], top_k=over_fetch)`. Les 17 tests
bloc 33 passent sans modification (le vrai `VectorStore.search` est
exercé).

**Leçon** : les fakes doivent mimer **exactement** l'API réelle
(`search`, pas `query`). Pylance ne détecte pas ces divergences sans
`Protocol` ou `TypeAlias` explicite.

### D34.2-08 — Stub SBERT dans tests/memory/

**Contexte** : `SentenceEmbedder.embed()` fait
`if not is_sentence_transformers_installed(): raise` **avant**
`_ensure_model()`. Le `model_factory` injecté ne contourne donc pas
le check. En CI minimale (sans `[semantic]`), 14 tests mémoire
échouaient.

**Décision** : fixture `_patch_sbert_available` (autouse) dans
`tests/memory/conftest.py` qui patche `is_sentence_transformers_installed`
→ `True`. Scopé à `tests/memory/`, pas à `tests/core/test_embedding.py`
(qui teste le vrai comportement).

**Leçon** : un fake injecté ne contourne pas les gardes de sécurité
**au-dessus** de son point d'injection. Vérifier l'ordre des checks
dans la méthode qui utilise le fake (D28-quater réappliquée).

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

## Métriques 34.2

| Métrique | Valeur |
|----------|--------|
| Commits | 5 (memory / orchestrator / planning / bridge / docs) |
| Fichiers sources modifiés | 6 |
| Fichiers sources créés | 0 |
| Tests ajoutés | 17 (4 recall + 2 factory + 4 components + 7 planner) |
| Tests legacy adaptés | 2 (`test_integration_orchestrator.py`, `**_kw`) |
| LOC ajoutées (approx.) | ~800 (sources + tests) |

## Décisions 34.4

### D34.4-01 — Steps exécutables dans `PlanStep`

**Décision** : `PlanStep` gagne `type: str`, `tool: str | None`, `args: dict[str, Any]`.
`_step_from_dict` et `_step_to_dict` parsent et sérialisent ces champs.
`_PLAN_SCHEMA` expose `type` (dispatcher) + `tool` (ForgeCode) + `args`.

### D34.4-02 — `write_file` réussi = satisfait

**Décision** : dans `_semantic_gate`, si `last_result["success"] == True`
avec un `path`, on considère satisfait **sans** appeler l'évaluateur
(le diff vide est normal pour `write_file`).

### D34.4-03 — `TypeGuard` sur `_is_write_file_success`

**Décision** : `TypeGuard[dict[str, Any]]` pour que Pylance sache que
`last_result` est non-None après le check.

### D34.4-04 — `meta["last_edit_result"]` / `meta["last_handler_result"]`

**Décision** : `dispatch_edit` et `dispatch_handler` stockent le résultat
dans `meta` (stable), pas seulement dans `ctx.last_result` (écrasé).

### D34.4-05 — `EvaluationResult` synthétique

**Décision** : dans `_semantic_gate`, poser `meta["evaluation"]` avec
`EvaluationResult(satisfied=True, ...)` pour qu'`AutonomousLoop` s'arrête.

## Décisions 34.5

### D34.5-01 — `_remember_success` gère `memory=None`

**Décision** : `_remember_success` retourne silencieusement (DEBUG) si
`self._memory is None`, au lieu de `AttributeError`.

## Métriques 34.4 + 34.5

| Métrique | Valeur |
|----------|--------|
| Commits | 2 (`427011a`, `72c1e82`) |
| Fichiers modifiés | 40 (+481/−127) |
| Tests | 3386 passed, 1 skipped |
| Pre-commit | 7/7 |
| Xenon | 0 bloc C |
| Smoke test | `forge chat --autonomous --allow-unknown-files` → 1 itération, `final_satisfied=True` |
