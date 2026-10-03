# Changelog — ForgeCode

Toutes les modifications notables du projet.

Format basé sur [Keep a Changelog](https://keepachangelog.com/fr/1.1.0/).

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

## [Unreleased]

### Planned
- Extension du benchmark (20-30 tâches, 10+ specs).
- Qualité agents (debugger, reviewer, architect).
- Packaging final (PyPI, `install.sh`, wheel).
- Robustesse (timeouts, reprise, parallélisation).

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

## [v0.6.8] — 2026-10-02

### Changed
- Réorganisation de `doc/` : fichiers actifs séparés du suivi historique.
  - `doc/` : BUGS.md, DIAGNOSTIC_ORCH.md, BENCHMARK_AGENTIC.md, BENCHMARK.md, CONFIG.md, CHANGELOG.md.
  - `doc/suivi/` : `etape_*.md`, `terminer/`, `README.md`.
  - `doc/archive/` : `general.md`, `ia_prompt.md`, `recap.md`, `refactor.txt`.
