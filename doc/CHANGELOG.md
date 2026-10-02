# Changelog — ForgeCode

Toutes les modifications notables du projet.

Format basé sur [Keep a Changelog](https://keepachangelog.com/fr/1.1.0/).

---

## [Unreleased]

### Planned
- CLI unifié (`forge benchmark`, `forge rank`, `forge run`, `forge config`).
- Documentation utilisateur (`README.md`, `GETTING_STARTED.md`).
- Extension du benchmark (20-30 tâches, 10+ specs).
- Qualité agents (debugger, reviewer, architect).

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
