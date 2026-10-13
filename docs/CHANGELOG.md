# Changelog — ForgeCode

Toutes les modifications notables du projet.

Format basé sur [Keep a Changelog](https://keepachangelog.com/fr/1.1.0/).

---

## [Unreleased]

### Added

- **#31-bis — `quality_metrics` alimentées dans le bench** :
  nouveau module `workflow_orch/quality_measure.py` qui mesure
  pylint (moyenne) et xenon (rang max) avant/après le workflow,
  via les tools `run_pylint` / `run_xenon`. Intégration dans
  `runner.py` (chemins normal et erreur). Le poids `WEIGHT_QUALITY`
  (25%) du scorer est désormais actif pour les tâches qui
  déclarent `expected.quality`.
  - Rétrocompat stricte : pas de `expected.quality` → comportement
    inchangé.
  - +22 tests (`test_quality_measure.py`).
- **Tests orchestrateur avec LLM factice** (`tests/benchmarks/orchestrator/`) :
  7 tests déterministes <1s, sans Ollama. `OrchFakeLLM` +
  `FakeModelManager` injectés via `OrchestratorConfig.model_manager`.
  Permet de tester le pipeline complet (planner → executor → review →
  finish) en CI.
- **`canonical_id` obligatoire** dans `LLMSpec` : identité sémantique
  du modèle (modèle + quantization), indépendante du backend et du
  device. Ex. `llama3.1-8b-q4km`. Validation `__post_init__`.
- **Sortie JSON du benchmark simple** : `runs/<ts>.json` +
  symlink `runs/current.json`. Format aligné sur l'agentic
  (`{"metadata": {...}, "cells": [...]}`). Nouvelle API
  `report.render_json()`, `report.write_runs()`.
- **Jointure cross-benchmark** : `loader.merge_cells` joint désormais
  sur `(canonical_id, backend, device)` au lieu de `spec_id` brut.
  Fallback `spec_id` + dérivation best-effort + `log.info` pour les
  données historiques.
- **Options CLI simple** : `--runs-dir` (dossier d'archivage) et
  `--no-save` (désactive markdown + JSON).
- **Affichage ranking** : `canonical_id (backend, device)` au lieu du
  seul `spec_id`.
- **`test_canonical.py`** : 5 tests (dérivation suffixe, jointure 1↔1,
  distinction device).
- **Support multi-fichiers** : `initial_files` dans `workflow_orch.py`.
  Permet de fournir un workspace à N fichiers au benchmark.
- **4 tâches complexes** (`benchmarks/agentic/tasks/`) :
  - `analysis_explore` : force `analysis_used=True`
  - `debug_complex` : force `debugger_used=True`
  - `architect_complex` : force `architect_used=True` (10+ steps)
  - `architect_refactor` : refactoring multi-fichiers réussi

### Fixed
- **#29-ter** : `auto_refactor` ne duplique plus les setups partagés
  entre helpers. Les setups sont calculés une seule fois dans la
  fonction principale et passés en paramètres aux helpers `_check_N`.
  +4 tests, 1 test adapté. Résultat : 2642 passed, pylint 10/10.
- **#32-bis** : `StepsCleanup` distingue désormais cascade et
  extraction multiple. Les cibles sont inférées du `user_input`
  (patterns `into`/`vers`/`dans` avec séparateurs `,` / `and` /
  `et` / `puis` / espaces) et exclues des candidats source dans
  `_extract_source`. Corrige le cas `refactor_complex_class` où
  `base.py` était choisi à tort comme source à la place de
  `shapes.py`.
- **#10** : newline finale standardisée sur 15 fichiers (docs,
  README, 2 modules `src/`). Le conflit entre `end-of-file-fixer`
  et pylint `C0305` est résolu : exactement une newline finale
  par fichier.
- **`loader.load_simple_cells`** : ne retournait jamais rien (le
  benchmark simple ne produisait pas de JSON `cells[]`). Code mort
  fonctionnel rendu vivant par la sortie JSON du simple.
- **Ligne trop longue** `ranking/report.py:114` (102 chars).
- **Patch** : validation Python via `ast.parse` au lieu du check naïf
  `"def" not in code`. Accepte les scripts sans fonction (imports purs,
  `if __name__ == "__main__":`).
- **Executor** : `NO_TESTS` n'est plus traité comme erreur technique
  (pytest retourne 5 quand aucun test n'est collecté).
- **Typage pyright** : 14 erreurs historiques corrigées.
  - `BaseAgent.run` : `-> str` → `-> Dict[str, Any]`
    (7 sous-classes retournaient déjà un `dict`).
  - `BaseLLM.stream_completion` : base passée en `def` non-async
    (`-> AsyncIterator[str]`) pour refléter le contrat async generator
    des 3 impls (`lazy_llm`, `ollama`, `llama_cpp`). Résout aussi le
    faux positif pylint `W0236` (`invalid-overridden-method`).
  - `Tool.run` : base élargie à `*args, **kwargs` pour accepter les
    signatures nommées des 3 tools patch (`apply_patch`,
    `generate_diff`, `generate_patch_from_instructions`).
  - `SearchArgs` : normalisation en `dict[str, Any]` dans
    `handlers/search/handler.py` avant passage à `execute_search` et
    `format_search_result`.
- **Pylint** : faux positifs neutralisés localement sur les extensions
  C — `no-member` (ollama), `no-name-in-module` + `import-error`
  (llama_cpp). Correction des cosmétiques associés
  (trailing whitespace, import dupliqué, `if` → `max()`,
  indentation du séparateur).

### Changed
- **`LLMSpec`** : `canonical_id` est désormais un argument obligatoire.
  Toutes les instanciations doivent le fournir.
- **25 fixtures de tests** mises à jour (`canonical_id="test-canonical"`).
- **`RankedCell` / `RankedModel` / `Recommendation`** : 3 nouveaux
  champs (`canonical_id`, `backend`, `device`).

### Refactoring
- **`splitter.py` découpé en package** (2026-10-13) : le fichier
  `tools/system/auto_refactor/splitter.py` (590 LOC) dépassait le
  seuil de 500 LOC fixé au #35. Découpé en package :
  - `splitter/__init__.py` : API publique (`split_function`)
  - `splitter/common.py` : helpers partagés (indentation, extraction)
  - `splitter/classic.py` : cas guards + 1 helper
  - `splitter/regions.py` : cas multi-régions avec paramètres
  Aucun changement fonctionnel.
- **Xenon B partout + split des fichiers > 500 LOC** (2026-10-13) :
  ramener tous les blocs sous le rank B (`xenon --max-absolute B`) et
  splitter les fichiers > 500 LOC. **Résultat : 19 blocs C → 0.** Le
  projet passe `make complexity` sans aucune erreur xenon pour la
  première fois.
  - **16 fichiers refactorés** (dont 10 hors périmètre initial).
  - **9 packages créés** (30+ sous-modules) :
    `benchmarks/agentic/{report,scorer,workflow_orch,harness,run,sandbox}/`,
    `benchmarks/simple/scorer/`,
    `tools/system/auto_refactor/analyzer/`,
    `agents/orchestrator/planner_flow/steps_cleanup/`.
  - **7 fichiers découpés en fonctions** (helpers extraits) :
    `workflow_llm.py`, `ranking/run.py`, `simple/harness.py`,
    `simple/report.py`, `reviewer_strict.py`, `system_commands.py`,
    `auto_refactor/splitter.py`.
  - **Dette #35 fermée.**
  - **Validation** : 2611 tests, pylint 10.00/10, aucune régression.
  - **Commits** : `cbda603` → `4994ffd`.

### Planned
- Extension du benchmark (20-30 tâches, 10+ specs).
- Packaging final (PyPI, `install.sh`, wheel).
- Robustesse (timeouts, reprise, parallélisation).
- ~~Fix propre `#32-bis` (`StepsCleanup` source/target).~~ ✅ (2026-10-13)
- ~~Alimenter `quality_metrics` dans le bench (`#31-bis`).~~ ✅ (2026-10-13)
- ~~Redondance setups `auto_refactor` (`#29-ter`).~~ ✅ (2026-10-13)

---

## [v0.8.5] — 2026-10-11 — Mesure énergétique + 13 tâches valides

### Ajouté

- **Mesure de consommation énergétique** (`power_monitor.py`) :
  - GPU via NVML (`nvidia-ml-py`) — mesure exacte
  - CPU via estimation TDP × 0.7
  - Champs `power_wh`, `power_details` dans `SandboxResult`
  - Champs `total_power_wh`, `power_details` dans `WorkflowScore`
  - Champ `total_power_mean_wh` dans `CellSummaryAgentic`
  - Colonne Énergie dans le rapport markdown
  - Colonne Énergie dans `bench_compare.py`
- **10 tâches valides** (après nettoyage) :
  - `algo`, `analysis_explore`, `api`, `bug_fix`, `debug_complex`
  - `extract_class_with_decorators`, `feature`, `fibonacci`
  - `fix_subtle_bug`, `refactor_algorithmic`, `refactor_complex_class`
  - `refactor_split` (12 tâches + `async_conversion`)
- **Makefile** : catégories `QUICK`, `BASE`, `REFACTOR`, `QUALITY`
- **`bench-quick-tasks`** : 3 tâches rapides
- **Tests** : +7 (mesure puissance + 3 fix shape)

### Corrigé

- **#33** : `measure_power` n'englobait pas le LLM (bug de propagation)
  - Cause : `score_workflow` appelé avant la sortie du `with`
  - Fix : modifier `score.total_power_wh` après le `with`
- **#32** : `StepsCleanup` inverse source/target sur 3+ extract_to_file
  - Fix temporaire : `SOURCE FILE: <file>` dans les instructions
- **`api.json`** : ajouter `import json` (LLM oubliait l'import)
- **`async_conversion.json`** : 3 tentatives de fix (sans succès, dette #34)
- **`architect_complex` + `architect_refactor`** : supprimées (obsolètes)

### Résultat bench 7b (13 tâches)

- **Moyenne** : 0.893 (12/13 external pass)
- **Énergie totale** : 16.8 Wh
- **Temps moyen** : ~20s par tâche

### Métriques

| Indicateur | v0.8.4 | v0.8.5 |
|---|---|---|
| Tests | 2611 | **2611** (stables) |
| Pylint | 10.00/10 | 10.00/10 |
| Pyright | 0 erreur | 0 erreur |
| Tâches de bench | 15 | **13** |
| Mesure énergie | ❌ | ✅ |

---

## [v0.8.4] — 2026-10-10 — Bench étendu + 6 nouvelles tâches

### Ajouté

- **6 nouvelles tâches de bench** :
  - `refactor_complex_class` : 3 classes ABC + héritage + factory
  - `extract_class_with_decorators` : @property/@setter/@staticmethod
  - `fix_subtle_bug` : piège subtil (off-by-one)
  - `refactor_algorithmic` : O(n²) → O(n)
  - `async_conversion` : sync → async (asyncio.gather)
  - `refactor` : refactoring simple
- **`docs/BENCH.md`** : guide complet + résultats multi-modèles
- **Makefile** : 20+ cibles pour le bench
  - `bench-7b`, `bench-14b`, `bench-32b`
  - `bench-multi`, `bench-all`
  - `bench-task TASK=X MODEL=Y`
  - `bench-refactor`, `bench-quality`
  - `bench-verify`, `bench-summary`, `bench-report`
  - `bench-clean`, `bench-clean-reports`
- **`scripts/bench_compare.py`** : script de comparaison des runs

### Corrigé

- **#32** : `StepsCleanup` inverse source/target sur les tâches avec
  3+ `extract_to_file` → fix temporaire via `SOURCE FILE:` dans les
  instructions. Dette #32-bis (fix propre).

### Résultat bench

- **7b = 14b = 32b** sur les 7 tâches mesurées (score ~0.91)
- **`qwen2.5-coder:7b-instruct` recommandé** :
  - Score max
  - 5× plus rapide que le 32b
  - 100% GPU (pas de swap)

### Métriques

| Indicateur | v0.8.3 | v0.8.4 |
|---|---|---|
| Tests | 2611 | 2611 (stables) |
| Pylint | 10.00/10 | 10.00/10 |
| Pyright | 0 erreur | 0 erreur |
| Tâches de bench | 10 | **16** (+6) |
| Cibles Makefile bench | 0 | **20+** |

---

## [v0.8.3] — 2026-10-10 — Bench multi-modèles + scorer granulaire

### Ajouté

- **Scorer granulaire** (`external_score: Optional[float]`) :
  ratio [0, 1] des tests externes passés au lieu d'un booléen binaire
- **`_parse_external_score()`** : parse la sortie pytest
  (`17 passed, 7 failed` → 0.708)
- **`SandboxResult.external_score`** : nouveau champ propagé dans
  `to_dict()`
- **Section `IMPORTS NOTE`** dans `refactor_split.json` : clarifie
  les dépendances inter-fichiers
- **10 tests** : `TestScoreExternalTestsGranular` (6) +
  `TestExternalScoreGranular` (4)

### Corrigé

- **#31** : `refactor_split.json` demandait pas `from models import User`
  dans `utils.py` → `NameError` → 7 tests externes échouaient → score
  plafonné à 0.513 pour tous les modèles
- **`_score_external_tests`** : utilise désormais `external_score`
  granulaire si disponible, fallback binaire sinon

### Résultat bench multi-modèles

| Modèle | Score | `external` | Verdict |
|---|---|---|---|
| `qwen2.5-coder:7b-instruct` | **0.913** | ✅ | 🥇 Recommandé |
| `qwen2.5-coder:14b-instruct-q4_K_M` | **0.913** | ✅ | 🥈 Alternative |
| `qwen2.5-coder:32b-instruct-q4_K_M` | **0.913** | ✅ | 🚫 50/50 CPU/GPU |

**Score +0.400** pour chaque modèle vs avant le fix.

### Documentation

- `docs/BENCH.md` — guide complet + résultats multi-modèles

### Métriques

| Indicateur | v0.8.2 | v0.8.3 |
|---|---|---|
| Tests | 2601 | **2611** (+10) |
| Pylint | 10.00/10 | 10.00/10 |
| Pyright | 0 erreur | 0 erreur |
| Score bench `refactor_split` | 0.513 | **0.913** |

### Notes

- **Rétrocompat stricte** : les tâches sans `external_score` gardent
  leur score binaire historique.
- **#31-bis (dette)** : la dimension `QUALITY` (25% opt-in) n'est pas
  encore alimentée par le pipeline bench.

---

## v0.8.2 — 2026-10-10

### Ajouté

- **Pattern régions** dans `auto_refactor` (#29-bis) : découpe les
  fonctions avec setups interleaved entre guards en helpers
  `_check_N` (rank A garanti)
- **Héritage transitif** : chaque helper recalcule ses setups
  hérités (pas de `NameError`)

### Tests

- +9 tests (analyzer + splitter + exécution bout-en-bout)
- 2601 tests au total

### Corrigé

- #30-bis : clôture (test de non-régression `normalize=True` seul)
- #29-bis : split en cascade pour `_is_valid_check` (cc=11 → rank A)

---

## [v0.8.1] — 2026-10-10 — Phase B : tools déterministes

### Ajouts

#### Tools qualité (Phase B)
- `run_pylint` — pylint sur fichier/dossier (JSON structuré, score 0-10)
- `run_xenon` — complexité cyclomatique via radon cc (rangs A-F)

#### Tools déterministes
- `extract_to_file` — extrait du code d'un fichier source vers un
  nouveau fichier cible (prompt LLM + validation + quality gate)
- `auto_refactor` — split déterministe des fonctions complexes
  (pattern guards + corps) sans appel LLM

#### Configuration
- `QualityGateConfig` — 3 modes (`off` / `warn` / `strict`),
  surchargeable via `FORGECODE_QUALITY_*` (env)

#### Orchestrateur
- `quality_gate.py` — validation pylint + xenon + tests après patch
- Intégration dans `PatchPipeline._review_and_decide` ET
  `ExtractToFileHandler.run` ET `AutoRefactorHandler.run`
- `steps_cleanup.clean_wrong_extract_steps` — filet de sécurité
  déterministe qui corrige les steps mal routés par le LLM

#### Benchmark agentique
- Tâche `refactor_split` : monolithe (2 blocs C) → 3 fichiers propres
- **Scoring multi-fichiers** : `find_all_files_in_workspace` +
  `extra_files` dans le sandbox
- Dimension **qualité** dans le scorer (25% opt-in via `expected.quality`)
- Alertes rapport : 🔴 Régression qualité, 🟡 Complexité introduite

### Corrigé
- **LLM ignore les instructions** (bug #24) : les LLM 14B ont un biais
  profond pour `generate_patch_from_instructions`. Solution : tool
  dédié `extract_to_file` + filet de sécurité `StepsCleanup`.
- **Scoring mono-fichier** (bug #25) : `find_solution_in_workspace`
  ne voyait que 1 fichier. Fix : collecte multi-fichiers + propagation
  à la sandbox.
- **Quality gate absent sur extract_to_file** (bug #26).
- **Prompt extract_to_file ne demandait pas de nettoyage** (bug #28).
- **LLM ne réduit pas la complexité** (dette #28) : solution
  déterministe avec `auto_refactor`.

### Documentation
- `docs/QUALITY.md` — guide complet du quality gate + auto_refactor
- `docs/BUGS.md` — bugs #24 à #30 documentés
- README : liens mis à jour

### Métriques

| Indicateur | v0.8.0 | v0.8.1 |
|---|---|---|
| Tests | 2459 | **2592** (+133) |
| Pylint | 10.00/10 | 10.00/10 |
| Pyright | 0 erreur | 0 erreur |
| Tools | 33 | **35** (+2) |
| Score bench `refactor_split` | < 0.5 | **0.86** |

### Notes

- **Rétrocompat stricte** : les tâches sans `expected.quality` gardent
  leur score exact.
- **Mode `warn` par défaut** : le gate n'impose rien tant qu'on ne
  passe pas en `strict`.
- **Dettes restantes** : #29-bis (split en cascade), #30-bis
  (superfluous-parens sur cas corner).

---

## [v0.8.0] — 2026-10-10 — Phase B : Quality Gate

### Ajouts

#### Tools qualité
- `run_pylint` — pylint sur fichier/dossier (JSON structuré, score 0-10)
- `run_xenon` — complexité cyclomatique via radon cc (rangs A-F)

#### Configuration
- `QualityGateConfig` — 3 modes (`off` / `warn` / `strict`),
  surchargeable via `FORGECODE_QUALITY_*` (env)
- Défaut : `warn` (rétrocompat, warnings visibles)

#### Orchestrateur
- `quality_gate.py` — validation pylint + xenon + tests après patch
- Intégration dans `PatchPipeline._review_and_decide`
- Helpers `_apply_quality_gate` + `merge_gate_into_review`

#### Benchmark agentique
- Tâche `refactor_split` : monolithe (2 blocs C) → 3 fichiers propres
- Dimension **qualité** dans le scorer (25% opt-in via `expected.quality`)
- `QualityMetrics` : pylint_before/after/delta, xenon_rank, flags
- Alertes rapport : 🔴 Régression qualité, 🟡 Complexité introduite
- Colonnes `Pylint Δ` + `Régressions` dans le résumé par spec

### Documentation
- `docs/QUALITY.md` — guide complet du quality gate
- `docs/BUGS.md` — dette #22 (Phase B terminée)
- README : lien vers `docs/QUALITY.md`

### Métriques

| Indicateur | v0.7.4 | v0.8.0 |
|---|---|---|
| Tests | 2459 | **2459** (aucun nouveau) |
| Pylint | 10.00/10 | 10.00/10 |
| Pyright | 0 erreur | 0 erreur |
| Xenon | 15 C acceptés | 15 C acceptés |

### Notes

- **Rétrocompat stricte** : les tâches sans `expected.quality` gardent
  leur score exact.
- **Mode `warn` par défaut** : le gate n'impose rien tant qu'on ne passe
  pas en `strict`.
- Les 15 C xenon sont des **faux positifs structurels** (dataclasses,
  orchestrateurs, parsers) documentés dans `docs/QUALITY.md`.

---

## [v0.7.4-orch-fake] — 2026-10-09

### Added
- **Tests orchestrateur avec LLM factice** :
  `tests/benchmarks/orchestrator/` (7 tests, <1s, sans Ollama).
- **`OrchFakeLLM`** : LLM factice par rôle (réponse unique configurable).
- **`FakeModelManager`** : `ModelManager` factice injecté via
  `OrchestratorConfig.model_manager`.

### Changed
- Aucune modification du code de production.

### Résultats
- 2314 → 2321 tests (+7).
- Exécution : <0.2s pour 7 tests (vs minutes avec Ollama).
- Commit : (à compléter).

---

## [v0.7.3-llm-prod] — 2026-10-09

### Added
- **Mode `llm-prod`** : workflow séquentiel identique à `llm` avec les
  prompts de prod (`prompts/autonomous/*.md`).
- **`prompt_sources.py`** : abstraction `PromptSource` avec
  `BenchPromptSource` (v4) et `ProdPromptSource` (prod + fallback bench
  pour `tester`/`tester_fix`).
- **`--mode llm-prod`** dans le CLI benchmark.

### Changed
- `roles.py` : les 6 `run_*` acceptent un `system_prompt` injectable.
- `workflow_llm.py` : `run_workflow` accepte `prompt_source`.
- `harness.py` : propage `prompt_source`.

### Fixed
- **Reviewer `write_file`** : les écrasements déclenchent désormais une
  review LLM réelle (avant : auto-approve systématique).
  - `tools/system/write_file.py` : capture `existed_before`.
  - `handlers/edit/tools/write_file.py` : propage `existed_before`.
  - `reviewer/signals/result_signals.py` : condition sur `existed_before`.
  - `reviewer/constants.py` : retire `write_file` de `AUTO_APPROVE_TOOLS`.

### Résultats
- **Triangulation** : `llm` ✅ vs `llm-prod` ❌ → les prompts prod ne
  sont pas autonomes, ils requièrent l'orchestrateur.
- 2299 → 2314 tests (+15).
- Commits : `92d371a`, `24a09b0`.

---

## [v0.7.2-canonical] — 2026-10-08

### Added
- `canonical_id` obligatoire dans `LLMSpec`
- Sortie JSON du benchmark simple (`runs/current.json`)
- Jointure `(canonical_id, backend, device)` dans le ranking
- `test_canonical.py` (5 tests)

### Fixed
- `loader.load_simple_cells` ne retournait jamais rien
- Ligne trop longue `ranking/report.py:114`

### Changed
- `LLMSpec.canonical_id` : argument obligatoire
- 25 fixtures mises à jour

### Résultats
- Tests : 2287 → 2292 (+5)
- pylint : 10.00/10
- pyright : 0 erreur
- Commit : `4bf7fbe`

---

## [v0.7.1-phase5-fixes] — 2026-10-04

**Polish reviewer : deadlock, post_handler, pre_generation.**

### Fixed
- **Deadlock `asyncio.Semaphore` non réentrant** dans le reviewer
  - Cause : `handler.py` appelait `run_controlled` alors que le
    dispatcher avait déjà acquis `parallel_semaphore`.
  - Fix : type central `RunControlled` (Optional[Callable]) +
    garde-fou anti-réentrance dans `base.run_controlled`.
- **Config modèles** : `debugger` et `analysis` sans modèle dédié
  - Fallback silencieux vers `reviewer_llama` (backend `llama_cpp`)
  - Requêtes HTTP 404 vers Ollama avec `llama3.1-8b-gguf`
  - Fix : `debugger_deepseek`, `analysis_deepseek` dans `models.json`
  - + warning explicite dans `ModelManager.get_by_role`
- **Double traitement du step `review`** (post_handler)
  - `handle_review_step` (dispatcher) stocke le verdict.
  - `handle_review_result` (post_handler) réanalysait et écrasait
    le verdict par `None` → rejet artificiel → boucle.
  - Fix : no-op pour step `review` dans `post_handler`.
- **`execution_context.last_patch = ""`** (string vide)
  - `json.loads("")` → JSONDecodeError + warnings bruyants.
  - Fix : `last_patch = None` + normalisation.
- **`pre_generation`** ne trouvait pas de `file_path`
  - Warning à chaque review, reviewer auto-approuvé sans contenu.
  - Fix : cascade `last_result` (JSON) en 4e position.
- **4 warnings cosmétiques** → `debug` (logs propres)
  - `No file_path found for pre-generation`
  - `NO 'patch_diff' in ctx.metadata`
  - `ctx.last_step is MISSING`
  - `ctx.metadata has NO 'patch' key`

### Added
- `src/forgecode/agents/orchestrator/executor/types.py` :
  type `RunControlled = Optional[Callable]`.
- `tests/agents/orchestrator/test_run_controlled_no_deadlock.py` :
  5 tests anti-régression.
- `tests/agents/orchestrator/executor/step/test_post_handler.py::TestReviewStep` :
  test `test_review_is_noop`.
- `FORGECODE_BENCH_WITH_REVIEW=1` : active le reviewer en benchmark.

### Changed
- `post_handler.handle_post_step` : step `review` → no-op.
- `execution_context` : `last_patch=None` (au lieu de `""`).
- `analyzer._deserialize_patch` : tolère `None` et `""` → `None`.
- `context_preparer.prepare_review_context` : normalise `""` → `None`.
- `logging.py` : `None` → `debug`, type inattendu → `warning`.
- `pre_generation._resolve_file_path` : cascade 4 niveaux.
- `reviewer/runner._log_context` : warnings → `debug` pour les
  cas légitimes.

### Résultats
- Benchmark : **1 seule itération** du planner (au lieu de 3).
- `reviewer_used=True`, `debugger_used=False`.
- **Logs propres** : plus aucun warning cosmétique.
- Reviewer reçoit un **vrai patch** à reviewer.
- Tests : **2284 passed** (2278 + 6).
- pyright : 0 warnings.

### Commits
- `9a5d0ea` Phase 5 — Polish final : logs propres + normalisation patch
- `16dd5c3` Phase 5 — Fix deadlock reviewer (asyncio.Semaphore non réentrant)

---

## [v0.7.1-phase6] — 2026-10-03

### Added
- Reviewer automatique après edit (injecté avant finish)
- Architect automatique si plan > 8 steps
- Analysis mentionné dans le prompt planner (conditionnel)
- `FORGECODE_DISABLE_AUTO_REVIEW=1` pour désactiver en test/benchmark

### Changed
- Module `executor/review/` unifié (suppression de `handlers/review/`)
- Clé de métadonnée unique : `review_result` (au lieu de `review` + `review_result`)
- Prompt planner enrichi : section `### analysis` + règle 11

### Fixed
- Mismatch de clé entre `flow.py` et `handlers/review/handler.py`
- Debugger transitivement mort (via reviewer jamais appelé)
- Reviewer jamais appelé (planner ne générait pas de step `review`)
- Architect jamais appelé (pas de déclencheur automatique)
- Analysis jamais appelé (prompt incomplet)

### Technical
- Tests : 2275 passed (-13, tests de l'ancien module review)
- pylint : 10.00/10
- Xenon : 14 C documentés (0 F, 0 D, 0 E)

---

## [v0.7.0] — 2026-10-03

**Refonte majeure : layout `src/`, CLI unifié, doc utilisateur.**

### Added
- **CLI unifié `forge`** (typer) : `chat`, `benchmark`, `rank`, `config`, `version`.
- **Helper `get_prompt_path()`** pour charger les prompts indépendamment du CWD.
- **`docs/GETTING_STARTED.md`** : installation et première utilisation.
- **`docs/CLI.md`** : référence complète des commandes `forge`.
- **`README.md`** réécrit : quick start, architecture, exemples.

### Changed
- **Layout `src/forgecode/`** : tous les modules migrés (core, agents, tools,
  sandbox, utils, models, memory, languages, benchmarks, prompts, plugins, chat).
- **`pyproject.toml`** : packaging complet (`[project]`, `[project.scripts]`,
  `[tool.setuptools]`, `[tool.pytest.ini_options]`, config pylint).
- **`doc/` → `docs/`** : convention respectée.
- **`main.py`** : shim de compatibilité (`python main.py <cmd>`).
- **`PROJECT_ROOT`** corrigé pour le layout `src/` (`parents[3]`).
- **`Makefile`** + **`.pre-commit-config.yaml`** : listes de modules mises à jour.
- **Scripts** : `run_agentic_benchmark.sh` utilise `forge benchmark` / `forge rank`.

### Fixed
- Import `core`, `agents`, `tools`, etc. → `forgecode.core`, `forgecode.agents`, ...
- Warnings pytest `UserWarning: .env.dev not found` (résolus par `PROJECT_ROOT`).
- Bug de label `OrchSpec` : `forgecode.models.json` au lieu de `models.json`.

### Removed
- Dossiers vides : `chat/handlers/`, `chat/renderers/`, `config/`.
- `cli/README.md` obsolète (archivé dans `docs/archive/`).
- `pytest.ini` (redondant avec `pyproject.toml`).
- Artefacts runtime : `src/forgecode/logs/`, `src/forgecode/workspace/`.

### Pylint
- **10.00/10** maintenu.
- Règles désactivées **localement** (avec justification) :
  `exec-used`, `import-error`, `too-many-locals`, `too-many-branches`,
  `too-many-statements`.
- Toutes les autres règles sont actives globalement.

### Tests
- **2288 passed**, zéro warning.
- Aucune régression malgré la migration complète.

---

## [v0.6.8] — 2026-10-02

### Changed
- Réorganisation de `doc/` : fichiers actifs séparés du suivi historique.
  - `doc/` : BUGS.md, DIAGNOSTIC_ORCH.md, BENCHMARK_AGENTIC.md, BENCHMARK.md, CONFIG.md, CHANGELOG.md.
  - `doc/suivi/` : `etape_*.md`, `terminer/`, `README.md`.
  - `doc/archive/` : `general.md`, `ia_prompt.md`, `recap.md`, `refactor.txt`.

---

## [v0.6.7] — 2026-09-27

### Added
- Documentation complète du benchmark agentique (`doc/BENCHMARK_AGENTIC.md`).

---

## [v0.6.6] — 2026-09-27

### Added
- `doc/DIAGNOSTIC_ORCH.md` : diagnostic complet du mode orch.
- `doc/BUGS.md` : dette technique et bugs connus.

---

## [v0.6.5] — 2026-09-27

### Changed
- Refactor de `agents/orchestrator/executor/step/executor.py` en modules focalisés.

---

## [v0.6.4] — 2026-09-27

### Added
- Tests externes par tâche (`benchmarks/agentic/tasks/external_tests/*.py`).
- Scoring pondéré : 40% du score vient des tests externes.

### Changed
- Fallback : score plafonné à 0.3 si pas de tests externes.

---

## [v0.6.3] — 2026-09-27

### Fixed
- Warning "NO patch key" (faux positif) dans `_log_context_before`.

---

## [v0.6.2] — 2026-09-27

### Fixed
- Warning "patch LOST after dispatch" (faux positif) dans `_log_patch_after`.

---

## [v0.6.1] — 2026-09-27

### Changed
- Migration `logging` → `LoggerManager` sur 8 fichiers.

---

## [v0.6.0] — 2026-09-26

### Added
- Benchmark orch : **6/6 tâches passent** 🎉
- Extraction des fences markdown dans `llm_output_cleaner`.
- Prompt planner : préfère `generate_patch_from_instructions` pour les transformations structurelles.
- Support des méthodes de classe dans `_build_default_tests`.

### Fixed
- `llm_output_cleaner` jetait les classes et imports.
- `feature` échouait car `subtract` était cherché comme fonction top-level.

---

## [v0.5.12] — 2026-09-26

### Fixed
- Validation syntaxique (`ast.parse`) dans `result_builder`.
- Détection des strings JSON-encodées dans `edit_error_detector`.

---

## [v0.5.11] — 2026-09-26

### Fixed
- `==` → `in` dans `EDIT_STEP_TYPES` (retry_loop).

---

## [v0.5.10] — 2026-09-26

### Fixed
- Validation `replace_body` : rejette les `new_body` contenant une classe/fonction.

---

## [v0.5.9] — 2026-09-26

### Fixed
- Extraction cascade stricte dans `find_solution_in_workspace`.
- Cleanup par snapshot dans `run_workflow_orch`.

---

## [v0.5.8] — 2026-09-26

### Fixed
- `build_request` : passait une string au lieu d'une instance `BaseLLM`.
- Cohérence du hash : trailing newline normalisé.

---

## [v0.5.7] — 2026-09-26

### Added
- Prompts v3 (coder/tester/tester_fix/debugger).

---

## [v0.5.6] — 2026-09-26

### Added
- Benchmark orchestrateur (mode `orch`).

---

## [v0.5.5] — 2026-09-25

### Added
- Premier benchmark agentique.

---

## [v0.5.3] — 2026-09-25

### Added
- CLI ranking (`v0.5.3-ranking-cli`).

---

## [v0.5.2] — 2026-09-25

### Added
- Classement pondéré (`v0.5.2-ranking`).

---

## [v0.5.1] — 2026-09-25

### Added
- Benchmark agentique (mode `llm`).

---

## [v0.5.0] — 2026-09-25

### Changed
- Restructuration de `benchmarks/` (`simple/`, `agentic/`, `ranking/`).
