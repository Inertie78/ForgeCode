# Changelog — ForgeCode

Toutes les modifications notables du projet.

Le format suit [Keep a Changelog](https://keepachangelog.com/fr/1.1.0/)
et le projet adhère au [Semantic Versioning](https://semver.org/).

## [Unreleased]

### À venir
- B.5.4 : `/run` modes `react` / `auto`
- Persistance de session (`forge --resume`)
- Multi-sessions dans la TUI
- Prompt streaming (token par token dans le transcript)

---

## [0.9.3] - 2026-12-13

### Added
- **Registre unifié de commandes** (`forgecode.commands`).
- **`CommandContext` Protocol** (rendu transport-agnostique).
- **`memory.procedural`** (TUI) et **`memory.long-term`** (CLI) séparés.
- **`help`** généré du registre (CLI + TUI cohérents).
- **`doctor`** : mode `--json` avec séparation stdout/stderr.
- **ADR-001 à ADR-029** documentés (`docs/adr/`).

### Changed
- `cli/app.py` : génère les commandes depuis le registre.
- `SlashDispatcher` : lit le registre (fallback legacy pour `quit`/`exit`).
- `chat` : migré au registre avec `launch_tui` injecté (ADR-027).
- `help` : migré au registre (`help_command.py` pour éviter `W0622`).

### Deprecated
- `forge memory stats` → `forge memory long-term stats`.
- `/memory stats` → `/memory procedural stats`.
- `cli/commands/{chat,config,doctor,summary,version}.py` supprimés.

### Fixed
- **Cyclic import** `commands` ↔ `cli` ↔ `chat.tui` (résolu par injection `launch_tui`).
- **`W0406 import-self`** dans `cli/commands/__init__.py`.

### Documentation
- `docs/adr/` : 7 ADR structurantes (001, 002, 006, 013, 016, 027, 028, 029).
- `docs/COMMANDS.md` : table CLI + TUI.
- `docs/ARCHITECTURE.md` : vue d'ensemble `commands/`.
- `docs/CHANGELOG.md` : section `[0.9.3]`.

### Migration
- **19 commits** (de `9e188c2` à `92818e0`).
- **+200 tests** (de 3487 à 3612).
- **0 régression fonctionnelle**.

## [0.9.2] — 2026-12-12 — B.5.4 : `/run` multi-modes

### Ajouté

- **`/run` modes `react` et `auto`** :
  - `run_react` : boucle ReAct headless avec budget et émission d'événements
  - `run_auto` : boucle autonome sans gate sémantique (via `NullEvaluator`)
  - `run_autonomous` : comportement historique (inchangé)
  - Dispatch automatique dans `FileCommands.cmd_run` selon `tui.state.mode`

- **`Evaluator` (Protocol)** : protocole commun aux évaluateurs
  (`SemanticEvaluator` et `NullEvaluator`).
- **`NullEvaluator`** : évaluateur no-op, retourne toujours `satisfied=True`.

### Modifié

- **`AgentOrchestrator`** :
  - `react_loop` → `react_loop_events` (générateur) + wrapper rétrocompatible
  - `AutonomousLoop.__init__` accepte `Evaluator` (au lieu de `SemanticEvaluator`)
- **`FileCommands.cmd_run`** :
  - Signature `on_run(objective)` → `on_run(objective, mode)`
  - Suppression du garde-fou `mode != "autonomous"`
- **`ChatTUI._run_objective`** :
  - Signature `(objective)` → `(objective, mode="autonomous")`
- **`_run_real_loop`** : dispatch selon `mode` (react/auto/autonomous)

### Tests

- **+4 tests** `test_run_react.py` (boucle ReAct, émission d'événements, budget)
- **+10 tests** `test_file_cmds.py` (dispatch multi-modes)
- **Rétrocompat** : 3482 → 3485+ tests, 0 régression

### Dette fermée

- **#36** : B.5.4 (`/run` modes `react` / `auto`) — ✅ résolue.

---

## [0.9.1] — 2026-12-12 — Phase TUI

### Ajouté

#### TUI (Interface utilisateur)
- **TUI complète** (`forge` sans argument) avec trois zones :
  transcript, composer, status bar.
- **14 slash-commands** : `/help`, `/status`, `/mode`, `/budget`,
  `/run`, `/model list|current|use`, `/files`, `/memory stats|forget|show`,
  `/sandbox`, `/quit`, `/exit`.
- **Auto-complétion** des slash-commands (tabulation).
- **Mode `--mock-llm`** : TUI avec LLM factice, pas besoin d'Ollama.
- **3 modes** : `react`, `auto`, `autonomous`.

#### Architecture TUI (`chat/tui/`)
- Modularisation complète : `layout/`, `events/`, `commands/`.
- `TranscriptWindow`, `ComposerWindow`, `StatusBar` + `UIState`.
- `LoopConsumer` : consomme les 10 `LoopEventType`.
- 10 formatters (`render_*`) pour l'affichage.
- `SlashDispatcher` : routage async des slash-commands.

#### Bus d'événements typé
- `LoopEventType` (enum, 10 valeurs) + 10 dataclasses `LoopEvent`.
- `to_dict` / `to_json` : sérialisation JSON (contrat public verrouillé).
- `emit_loop` / `subscribe_loop` : API typée (async).
- `publish_nowait` / `subscribe` : API legacy (sync) préservée.
- `to_legacy_events` : compatibilité UI.

#### Boucle autonome (chantiers 31-34)
- `AutonomousPlanner` (chantier 31).
- `SemanticEvaluator` (chantier 32).
- `ProceduralMemory` (chantier 33).
- `AutonomousLoop` + `run_autonomous` (chantier 34.3).
- `recall` dans le planner (chantier 34.2).
- Steps exécutables (chantier 34.4).

#### Outils et modèles
- `reviewer_llama` (GGUF via `llama_cpp`) — backend validé.
- `forge` : TUI (CLI unifié).
- Extra `[tui]` dans `pyproject.toml` (`prompt-toolkit>=3.0`).

### Corrigé (session CI)

- **CI `prompt_toolkit`** : `ModuleNotFoundError: No module named 'prompt_toolkit'`
  bloquait la collecte de ~494 tests (39 TUI + ~450 transitifs via
  `forgecode.chat.tui`). Ajout de l'extra `[tui]` et de `prompt-toolkit`
  dans `[dev]` et `[all]` (`pyproject.toml`). Commit `0615e11`.
- **`conftest.py`** : `pytest.importorskip("prompt_toolkit")` était placé
  **après** `from tests.chat.tui._fakes import ...`, donc le
  `ModuleNotFoundError` se déclenchait avant le skip. Déplacé en premier,
  avec `disable=wrong-import-position` au niveau fichier. Commit `07ad21c`.
- **`serialization.py`** : `to_dict` avait une complexité cyclomatique
  de rank C (xenon). Refactor en registry (`_SERIALIZERS`), complexité
  passée à rank A. Format JSON préservé. Commit `0615e11`.

### Ajouté (session CI)

- **`tests/core/events/test_serialization.py`** (19 tests) : verrouille le
  contrat JSON public de `to_dict`/`to_json` (golden dict par type,
  exhaustivité des `LoopEventType`, fail-fast sur type inconnu, unicode).
  Commit `2ad4f97`.
- **`docs/TUI.md`** (501 lignes, français) : guide utilisateur et
  développeur (démarrage rapide, interface, slash-commands, modes,
  architecture, bus d'événements, tests, debug, limitations, roadmap).
  Commit `1ca18b6`.
- **`docs/screenshots/`** : placeholder (`.gitkeep`) pour futures captures
  d'écran de la TUI. Commit `bae61a2`.
- **Tests commandes** : 4 fichiers, 40 tests (`test_model_cmds.py`,
  `test_file_cmds.py`, `test_memory_cmds.py`, `test_sandbox_cmds.py`).
  Couvre `/model list|current|use`, `/files`, `/run` (garde-fou mode),
  `/memory stats|forget|show`, `/sandbox`. Commit `a6c6d29`.

### Tests

- **3426 → 3485 tests** (estimation, à confirmer sur la CI finale) :
  - **+40 tests commandes** : `test_model_cmds.py`, `test_file_cmds.py`,
    `test_memory_cmds.py`, `test_sandbox_cmds.py` (commit `a6c6d29`).
  - **+19 tests sérialisation** : `test_serialization.py` (commit `2ad4f97`).
  - **+1 skip** : `prompt_toolkit` (garde-fou `importorskip`).
- **Détail des 40 tests commandes** :
  - `test_model_cmds.py` (11) : dispatch, list/current/use, erreurs
  - `test_file_cmds.py` (14) : /files (workspace/hidden/vide) + /run (garde-fou mode)
  - `test_memory_cmds.py` (9) : stats/forget/show
  - `test_sandbox_cmds.py` (3) : liste permissions, hint config, import error
- **Détail des 19 tests sérialisation** :
  - 10 tests golden (un par type d'événement)
  - 1 test exhaustivité (`every_event_type_has_serializer`)
  - 1 test fail-fast (`unknown_type_raises_type_error`)
  - 3 tests `to_json` (validité, unicode, idempotence)
- **pyright** : 0 errors.
- **pylint** : 10.00/10 (`src/` et `tests/chat/tui/`).
- **xenon** : passe (plus de rank C).
- **pre-commit / pre-push** : verts.

### Documentation

- **`docs/TUI.md`** : guide complet (501 lignes, français).
  - Démarrage rapide, interface, slash-commands, modes.
  - Architecture, bus d'événements, tests, debug.
  - Limitations et roadmap.
- **`docs/screenshots/`** : placeholder (`.gitkeep`).

### Dette restante

- B.5.4 : `/run` modes `react` / `auto` (seul `autonomous` supporté).
- Persistance de session (pas de `forge --resume`).
- Multi-sessions (une seule TUI à la fois).
- Prompt streaming (réponse affichée en bloc).
- Copie presse-papier (`Ctrl+Y`).
- Historique des commandes (`↑`/`↓` dans le composer).


---

## [0.9.0] — 2026-12-02

### Bloc 34.2 — `recall` dans le planner

- **feat(memory)** : `recall(..., *, outcome)` filtre après tri, avant troncature
- **feat(memory)** : `build_default_procedural_memory()` factory
- **feat(orchestrator)** : `OrchestratorConfig.procedural_memory` + `enable_procedural_memory`
- **feat(planning)** : `AutonomousPlanner.__init__(*, memory=None, recall_k=3)` + `SIMILAR_PLANS_BLOCK` dans le prompt
- **fix(orchestrator)** : `autonomous_bridge` propage `memory=orch.procedural_memory`
- **fix(memory)** : `recall` utilise `VectorStore.search` (pas `.query`) — bug latent D34.2-07

### Bloc 34.3 — point d'entrée prod `run_autonomous`

- **feat(orchestrator)** : `AgentOrchestrator.build_autonomous_context` (D34.3-01)
- **feat(orchestrator)** : `AgentOrchestrator.run_autonomous(objective, workspace, budget=None)` (D34.3-02)
- **feat(cli)** : `forge chat --autonomous --recall -p "..."` (D34.3-03)

### Tests & qualité

- **3392 tests** (vs 3372 avant)
- **pylint 10.00/10**, **pyright 0/0/0**, **xenon 0 bloc C**

### Bench agentique

- Bench 5 configs × 13 tâches : `qwen2.5-coder:7b-instruct` recommandé (0.881, 13/13, 18.1 Wh) — 5× plus rapide que le 32b pour le même score.

## [0.8.7] — 2026-10-14 — Context-ranking + bench 5 configs

### Added
- **context-ranking** : benchmark de ranking de fichiers (lexical/bm25/sbert/hybrid).
  Module `src/forgecode/benchmarks/context_ranking/` (loader, metrics, ranker, report, run).
  CLI `forge context-rank`. Dataset 30 queries. Commit `d6dca1f`.
- **context-ranking** : cache `SentenceTransformer` via `lru_cache` (1 chargement
  au lieu de 2 pour `sbert` + `hybrid`). Commit `xxx`.

### Changed
- **context-ranking** : `all-mpnet-base-v2` par défaut (D-RANK-4).
  Benchmark : hit@1 0.367 → 0.500 (+36%), mrr 0.538 → 0.614,
  ndcg@10 0.617 → 0.682. Commit `8484490`.
- **context-ranking** : `strategy: "sbert"` par défaut (D-RANK-1).
  Benchmark : sbert > bm25 sur toutes les métriques. Commit `ca7bc70`.
- **Makefile** : split en `make/*.mk` (variables, docker, quality, tests,
  bench, context-rank, clean). Commit `b31fab1`.

### Benchmarks

- **bench 5 configs** : 65 runs (7b, 14b, 32b, qwen3_27b, qwen3_30b) sur 13 tâches.
  - **7b** : 0.881 (13/13) — 18.1 Wh 🥇
  - **32b** : 0.881 (13/13) — 47.0 Wh
  - **14b** : 0.790 (10/13) — 21.2 Wh
  - **qwen3_30b** : 0.799 (10/13) — 19.7 Wh
  - **qwen3_27b** : 0.504 (4/13) — 84.2 Wh ❌ (tool calling cassé)
- **bench_compare.py** : découverte dynamique des modèles (plus de hardcode
  `["7b", "14b", "32b"]`). Supporte `--only` et `--last`.

### Fixed
- **pyright** : 17 warnings résolus (0 errors, 0 warnings).
  `nvidia-ml-py` au lieu de `pynvml` déprécié, `__all__` dans les
  `__init__.py`, suppression de `# type: ignore` inutiles. Commit `xxx`.
- **bench** : `OLLAMA_MAX_LOADED_MODELS=1` sur toutes les cibles
  (évite les OOM). Commit `b31fab1`.

## [v0.8.6] — 2026-10-13 — Nettoyage dettes

### Fixed

- **#10** : newline finale standardisée sur 15 fichiers (docs,
  README, 2 modules `src/`). Le conflit entre `end-of-file-fixer`
  et pylint `C0305` est résolu : exactement une newline finale
  par fichier. Commit `84d6bff`.
- **#32-bis** : `StepsCleanup` distingue désormais cascade et
  extraction multiple. Les cibles sont inférées du `user_input`
  (patterns `into`/`vers`/`dans` avec séparateurs `,` / `and` /
  `et` / `puis` / espaces) et exclues des candidats source dans
  `_extract_source`. Corrige le cas `refactor_complex_class` où
  `base.py` était choisi à tort comme source à la place de
  `shapes.py`. Commit `0ad9ad8`.
- **#31-bis** : `quality_metrics` alimentées dans le bench. Nouveau
  module `workflow_orch/quality_measure.py` qui mesure pylint
  (moyenne) et xenon (rang max) avant/après le workflow via les
  tools `run_pylint` / `run_xenon`. Le poids `WEIGHT_QUALITY` (25%)
  du scorer est désormais actif pour les tâches qui déclarent
  `expected.quality`. Rétrocompat stricte : sans `expected.quality`,
  comportement inchangé. +22 tests. Commit `db8f158`.
- **#29-ter** : `auto_refactor` ne duplique plus les setups partagés
  entre helpers. Les setups sont calculés une seule fois dans la
  fonction principale et passés en paramètres aux helpers `_check_N`.
  +4 tests, 1 test adapté. Commit `e7edcee`.

### Refactoring

- **`splitter.py` découpé en package** : le fichier
  `tools/system/auto_refactor/splitter.py` (590 LOC) dépassait le
  seuil de 500 LOC fixé au #35. Découpé en package :
  - `splitter/__init__.py` : API publique (`split_function`)
  - `splitter/common.py` : helpers partagés (indentation, extraction)
  - `splitter/classic.py` : cas guards + 1 helper
  - `splitter/regions.py` : cas multi-régions avec paramètres
  Aucun changement fonctionnel.

### Métriques

| Indicateur | v0.8.5 | v0.8.6 |
|---|---|---|
| Tests | 2611 | **2642** (+31) |
| Pylint | 10.00/10 | 10.00/10 |
| Pyright | 0 | 0 |
| Xenon | 0 C | 0 C |
| Fichiers > 500 LOC | 0 | 0 |

### Dettes fermées

4 dettes ouvertes fermées en une session :

- #10 (newline finale, `84d6bff`)
- #32-bis (StepsCleanup cascade vs multiple, `0ad9ad8`)
- #31-bis (quality_metrics dans le bench, `db8f158`)
- #29-ter (setups partagés + split package, `e7edcee`)

Dette restante : #34 (`async_conversion` sur 7b, décision après bench).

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
