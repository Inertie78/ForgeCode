# Bugs et dette technique

Documentation des bugs connus et de la dette technique restante.

**Dernière mise à jour** : 12 décembre 2026 (post-v0.9.1).

---

## Dettes ouvertes (2026-10-13)

| # | Description | Priorité | Effort |
|---|---|---|---|
| #34 | `async_conversion` échoue sur le 7b (limite modèle) | 🟢 | — |
| #36 | B.5.4 : `/run` modes `react` / `auto` (seul `autonomous` supporté) | 🟡 | 5-9h |

**Convention** : les dettes sont numérotées `#N`. Les extensions `-bis`, `-ter` désignent des sous-dettes non résolues lors du fix initial de `#N`.

---

## Dettes résolues (v0.9.1, 2026-12-12)

| # | Dette | Statut | Commit |
|---|---|---|---|
| — | CI `prompt_toolkit` manquant (`ModuleNotFoundError`, ~494 tests non collectés) | ✅ Résolu | `0615e11` |
| — | `conftest.py` `importorskip` mal placé (après `_fakes`) | ✅ Résolu | `07ad21c` |
| — | `serialization.py::to_dict` rank C (xenon) | ✅ Résolu | `0615e11` |
| — | Tests commandes manquants (`model`, `file`, `memory`, `sandbox`) | ✅ Résolu | `a6c6d29` |
| — | Contrat JSON non verrouillé (`to_dict`/`to_json`) | ✅ Résolu | `2ad4f97` |
| — | `docs/TUI.md` absent | ✅ Résolu | `1ca18b6` |

**Détail** :
- **CI `prompt_toolkit`** : extra `[tui]` ajouté à `pyproject.toml`, inclus
  dans `[dev]` et `[all]`. Débloque ~494 tests (39 TUI + ~450 transitifs
  via `forgecode.chat.tui`).
- **`conftest.py`** : `pytest.importorskip("prompt_toolkit")` déplacé avant
  l'import de `_fakes`, avec `# pylint: disable=wrong-import-position`.
- **`serialization.py`** : `to_dict` refactoré en registry (`_SERIALIZERS`),
  complexité C → A. 10 handlers individuels, testables isolément.
- **Tests commandes** : 40 tests (4 fichiers), utilisent `FakeTUI`/`FakeBus`,
  mockent les managers (pas d'appel Ollama/Chroma).
- **Contrat JSON** : 19 tests golden, exhaustivité, fail-fast, unicode.
- **`docs/TUI.md`** : guide complet (501 lignes, français), screenshots
  en placeholder.

---

## Bugs résolus (session 2026-10-13)

| # | Bug | Statut | Commit |
|---|---|---|---|
| 31-bis | `quality_metrics` alimentées dans le bench (poids QUALITY=0.25 actif) | ✅ Résolu | `db8f158` |
| 32-bis | Fix propre `StepsCleanup` source/target (cascade vs extraction multiple) | ✅ Résolu | `0ad9ad8` |
| 29-ter | Setups partagés passés en paramètres (zéro duplication) | ✅ Résolu | (à venir) |
| 35 | Split des fichiers > 500 LOC + xenon B partout | ✅ Résolu | `4994ffd` |
| 10 | Pre-commit `end-of-file-fixer` boucle sur CHANGELOG.md | ✅ Résolu | `84d6bff` |

Voir `#35` ci-dessous pour le détail.

---

## Bugs résolus (session 2026-10-10 — Phase B + auto_refactor)

| # | Bug | Statut | Commit |
|---|---|---|---|
| 31 | Bench multi-modèles non discriminant (imports + scorer binaire) | ✅ Résolu | `8f2fd84` |
| 24 | Pipeline multi-fichiers (`extract_to_file`) | ✅ Résolu | `5a954cb` |
| 25 | Scoring multi-fichiers (score 0.46 → 0.86) | ✅ Résolu | `5d6bdc5` |
| 26 | Quality gate sur `extract_to_file` | ✅ Résolu | `f2122cb` |
| 28 | Prompt refactoring dans l'extraction | ✅ Résolu | `77fc2a0` |
| 28-C | Tool `auto_refactor` déterministe | ✅ Résolu | `5c8026f` |
| 29 | Split récursif dans `auto_refactor` | ✅ Résolu | `71b8cc9` |
| 30 | Superfluous-parens (normalize opt-in) | ✅ Résolu | `06d235d` |
| 21 | `write_file` sur fichier existant → review LLM | ✅ Résolu | `92d371a` |
| 8 | Mode `llm-prod` (triangulation) | ✅ Résolu | `24a09b0` |
| 9 | LLM factice pour tester l'orchestrateur en CI | ✅ Résolu | (à compléter) |
| #3 | `canonical_id` manquant + jointure cassée | ✅ Résolu | `4bf7fbe` |
| #20 | Rôles `reasoning`/`reasoning_light` (non-dette) | ✅ Fermée | `897607f` |

**Détails** : voir les sections #24 à #31 ci-dessous.

## Bugs résolus (session 2026-10-04 — Phase 5 polish)

| # | Bug | Statut | Commit |
|---|---|---|---|
| 13 | Deadlock `asyncio.Semaphore` non réentrant (reviewer) | ✅ Résolu | `16dd5c3` |
| 14 | Config modèles manquants (debugger, analysis) | ✅ Résolu | `16dd5c3` |
| 15 | Double traitement step review (post_handler) | ✅ Résolu | `9a5d0ea` |
| 16 | `last_patch = ""` (JSONDecodeError) | ✅ Résolu | `9a5d0ea` |
| 17 | `pre_generation` ne trouve pas de `file_path` | ✅ Résolu | `9a5d0ea` |
| 18 | 4 warnings cosmétiques (logs bruités) | ✅ Résolu | `9a5d0ea` |

---

## Refonte CLI (v0.7.0)

La refonte R0-R3 a migré tous les modules vers `src/forgecode/`, unifié le CLI
sous `forge`, et nettoyé la dette accumulée. État : 2284 tests verts, 10.00/10 pylint.

### Règles pylint désactivées **localement** (justifiées)

Ces règles sont **actives globalement**, mais désactivées ponctuellement avec
justification en commentaire :

| Règle | Fichier | Raison |
|---|---|---|
| `exec-used` | `benchmarks/simple/scorer.py` | `exec()` nécessaire pour exécuter le code candidat |
| `import-error` | `benchmarks/agentic/tasks/external_tests/*.py` | module `solution` injecté dynamiquement par le scorer |
| `too-many-locals` | `benchmarks/agentic/sandbox.py:run_code_sync` | exécution sandbox complexe |
| `too-many-locals` | `benchmarks/agentic/workflow_orch.py:run_workflow_orch` | workflow complet, 31 variables locales |

**Action future** : refactorer ces fonctions en sous-fonctions quand le temps le permettra.

> **Note v0.7.1** : les `# pylint: disable=too-many-locals` sur
> `report.py:compute_alerts` et `chat/commands/system_commands.py:auto`
> ont été **retirés** après refactor (voir section « Dette Xenon »).

### Items reportés à plus tard

| # | Item | Priorité | Phase cible |
|---|---|---|---|
| R4.1 | Packaging final : `scripts/install.sh`, `scripts/dev.sh`, wheel, PyPI | 🟢 | Fin du projet |
| R4.2 | ~~Test `pip install -e .` dans un venv neuf~~ | ✅ | **Fait** (R3.5.5) |
| R4.3 | `.pre-commit-config.yaml` : liste pylint hardcodée à automatiser | 🟡 | R4 |
| R4.4 | `tests/` : réorganiser en miroir de `src/forgecode/` | 🟡 | Plus tard |
| R4.5 | `config/` (JSON) vs `src/forgecode/config/` (code) : clarifier | 🟡 | Phase 5 |
| R4.6 | ~~`pytest.ini` supprimé~~ : vérifié, rien perdu | ✅ | **Fait** |

---

## Bugs résolus (session v0.6.1 → v0.6.5)

Voir `doc/DIAGNOSTIC_ORCH.md` pour les détails.

| # | Bug | Statut | Fix |
|---|---|---|---|
| 1 | Warning "patch LOST after dispatch" (faux positif) | ✅ Résolu | `v0.6.2` |
| 2 | Warning "NO patch key" (faux positif) | ✅ Résolu | `v0.6.3` |
| 12 | Newlines finaux manquants (5 fichiers v0.7.1) | ✅ Résolu | hook `end-of-file-fixer` |

---

### #3 — `canonical_id` dans `LLMSpec`

**Statut** : ✅ **Résolu** (2026-10-07) — commit `4bf7fbe`

**Description initiale** : les specs `simple` et `agentic` n'ont pas
d'identifiant commun, ce qui empêche la jointure entre les deux
benchmarks.

**Constat après audit** : le problème était plus profond que prévu. Le
benchmark simple **ne produisait aucun JSON** exploitable (seulement du
markdown). `loader.load_simple_cells` était du **code mort fonctionnel** :
prêt à lire un format qui n'existait pas. La jointure n'avait donc
**jamais** fonctionné, indépendamment des `spec_id`.

**Solution** (prérequis 3a + cœur 3b) :

*3a — Sortie JSON du benchmark simple*
- `simple/harness.py` : `CellSummary` porte désormais `spec_id`,
  `canonical_id`, `model_name`, `device`. Helper
  `_device_from_gpu_layers()` (None → auto, 0 → cpu, >0 → gpu).
- `simple/report.py` : `render_json()` + `write_runs()` (archive
  horodatée + symlink `current.json`, pattern aligné sur l'agentic).
- `simple/run.py` : écrit l'archive JSON après le rapport markdown
  (options `--runs-dir`, `--no-save`).

*3b — `canonical_id` obligatoire + jointure*

- `LLMSpec.canonical_id` : champ **obligatoire** (validation
  `__post_init__`). Valeur = identité sémantique du modèle
  (modèle + quantization), ex. `llama3.1-8b-q4km`.
- `specs.json` : `canonical_id` ajouté aux 4 specs.
- `RankedCell` / `RankedModel` / `Recommendation` : portent
  `canonical_id`, `backend`, `device`.
- `loader.merge_cells` : joint sur `(canonical_id, backend, device)` au
  lieu de `spec_id` brut. Fallback `spec_id` + dérivation
  best-effort + `log.info` pour les données historiques.
- `ranking/report.py` : affiche `canonical_id (backend, device)`.

**Décision clé — device dans la clé de jointure** : la distinction
GPU vs CPU est **sémantiquement significative** pour la qualité du code
produit. La jointure à 3 clés permet de mesurer si le device affecte
la pertinence (question de recherche), au lieu de l'écraser.

**Effort réel** : ~4h (estimation initiale : 2-3h — sous-évaluait le
prérequis 3a).

**Tests ajoutés** : `test_canonical.py` (5 tests — dérivation, jointure
1↔1, distinction device). +25 fixtures `LLMSpec(...)` mises à jour.

**Bilan** : 2287 → **2292 tests**, pylint 10/10, pyright 0 erreur.

---

### #4 — Régression llamacpp-gpu × fibonacci (mode llm)

**Statut** : ✅ **Résolu** (2026-10-04)

**Constat** : impossible de reproduire le bug. Le bench passe
(`pass_rate = 1.0`, `n_errors = 0`) sur la spec
`llama3.1-8b-q4km-llamacpp-gpu`.

**Cause probable** : résolu par une session antérieure (fix parsing
prompt v3, sandbox, etc.).

**Commit** : (aucun — bug introuvable)

---

### #5 — Prompts v4 (`tester_fix` invente des valeurs)

**Statut** : ✅ **Résolu** (2026-10-04)

**Solution** : `TESTER_FIX_SYSTEM_PROMPT` réécrit dans
`benchmarks/agentic/roles.py` avec :
- Méthode obligatoire en 4 étapes (lire, exécuter mentalement,
  écrire la valeur calculée, ne pas inventer)
- Few-shot avec `fibonacci` (exactement la tâche qui bug)
- Interdiction explicite des valeurs « au hasard »

**Commit** : (à compléter)

---

### #8 — Mode `llm-prod` (triangulation)

**Statut** : ✅ **Résolu** (2026-10-09) — commit `24a09b0`

**Solution** : mode `llm-prod` ajouté.
- `prompt_sources.py` : abstraction `PromptSource` avec
  `BenchPromptSource` (v4) et `ProdPromptSource`
  (`prompts/autonomous/*.md` + fallback bench pour
  `tester`/`tester_fix`, absents en prod)
- `roles.py` : les 6 `run_*` acceptent un `system_prompt` injectable
- `workflow_llm.py` : `run_workflow` accepte `prompt_source`
- `harness.py` : propage `prompt_source`
- `run.py` : `--mode llm-prod`

**Résultat de triangulation** (test `fibonacci`,
`llama3.1-8b-q4km-llamacpp-gpu`, 1 run) :

| Mode | Prompts | Orchestrateur | Résultat |
|---|---|---|---|
| `llm` | bench v4 | ❌ | ✅ Aucune alerte |
| `llm-prod` | prod | ❌ | ⚠️ Score < 0.5, debugger 100%, échec |

**Conclusion** : les prompts de production **ne sont pas autonomes**.
Ils produisent des sorties structurées pour l'orchestrateur (plan JSON
`{agent, action, input}`, format ReAct avec `Thought:`/`Action:`).
Utilisés dans un workflow séquentiel direct, ils génèrent du code mal
parsé → boucle debugger → échec.

**Conséquence pratique** : toute évolution du workflow direct (mode
`llm`) doit utiliser les prompts bench (`roles.py`). Les prompts prod
sont **liés à l'orchestrateur** par contrat.

**Effort réel** : ~4h (design paramétrable plus lourd qu'estimé).

**Tests** : `test_prompt_sources.py` (15 tests).

---

### #9 — `benchmarks/orchestrator/` avec LLM factice

**Statut** : ✅ **Résolu** (2026-10-09) — commit (à compléter)

**Solution** : dossier `tests/benchmarks/orchestrator/` créé.

**Architecture** (aucune modification du code de prod) :
- `fake_llm.py` : `OrchFakeLLM` (une réponse par rôle, sans détection
  par marqueurs de prompt) + `FakeModelManager` (interface
  ModelManager : `get_current`, `get_config_for_role`, `get_by_role`)
- `responses.py` : réponses JSON par défaut (plan `write_file`, verdict
  `approve`)
- `conftest.py` : fixtures `workspace`, `fake_manager`, `fake_orch`
- `test_orch_smoke.py` (4 tests) : démarrage, agents avec LazyLLM
  pointant sur le fake, `handle_with_meta` sans crash
- `test_orch_pipeline.py` (1 test) : pipeline complet s'exécute
- `test_orch_reviewer.py` (2 tests) : décisions approve/reject

**Principe clé** : l'`AgentOrchestrator` utilise déjà des `LazyLLM` qui
chargent le modèle à la demande via `ModelManager`. On injecte un
`FakeModelManager` dans `OrchestratorConfig.model_manager` → tous les
agents reçoivent un LLM factice **sans toucher au code prod**.

**Vérifié dans les logs** : plan complet exécuté
(`Plan terminé via l'étape *finish*`) sans Ollama, en <0.2s.

**Effort réel** : ~2h30 (conforme à l'estimation 2-3h).

**Tests** : 7 tests, exécution <1s (CI-friendly).

---

### #10 — Pre-commit end-of-file-fixer boucle sur CHANGELOG.md

**Statut** : ✅ Résolu (2026-10-13, commit `84d6bff`)
**Priorité** : 🟢 Basse

**Cause** : le hook `end-of-file-fixer` ajoutait une newline finale
à plusieurs fichiers, mais ceux-ci étaient indexés sans newline
(ou avec des newlines multiples + espaces résiduels). Le hook
re-détectait le problème à chaque `pre-commit run` → boucle
apparente.

Deux fichiers (`summary.py`, `quality.py`) avaient en plus une
ligne vide finale avec espaces, vue à la fois par
`trailing-whitespace` et par pylint `C0305` → conflit triple.

**Fix** : standardisation « exactement une newline finale par
fichier » sur 15 fichiers (13 docs + README + 2 modules `src/`).

**Vérification** : `pre-commit run --all-files` × 3 consécutifs
→ 7/7 Passed, plus de boucle.

---

### #19 — Tâches complexes pour `agents_used` (Phase 5)

**Description** : le benchmark affichait toujours `architect_used=False` et
`analysis_used=False`. Les tâches étaient trop simples.

**Statut** : ✅ **Résolu** (2026-10-04)

**Solution** :
- Support `initial_files` dans `workflow_orch.py` (multi-fichiers)
- 4 tâches complexes :
  - `analysis_explore` → `analysis_used=True`
  - `debug_complex` → `debugger_used=True` (mécanisme validé, à itérer pour cas légitime)
  - `architect_complex` → `architect_used=True` (description décomposée, plan échoue)
  - `architect_refactor` → refactoring multi-fichiers réussi
- Fix `ast.parse` (patch accepte les scripts sans `def`)
- Fix `NO_TESTS` (plus de faux positif du debugger)

**Commits** : (à compléter)

---

### #20 — Rôles `reasoning` / `reasoning_light` (description initiale inexacte)

**Statut** : ✅ **Non-dette** (2026-10-07)

**Description initiale** : « `reasoning` et `reasoning_light` sont
configurés mais aucun agent ne les utilise. »

**Constat après audit** : la description était **inexacte**. Les rôles
sont bel et bien **câblés** :

- `models/selection/scoring/task_score.py` : scores par tâche
  (`analysis: reasoning=4`, `refactor: reasoning=2`, etc.)
- `models/selection/task_rules.py:8` : mots-clés déclencheurs
- `models/fallback/fallback_rules.py:35-39` : chaîne de fallback
  `reasoning → reasoning_light`
- `models/core/config_validator.py:17,20` : rôles whitelistés
- `tools/patch/.../constants.py:34` : `reasoning` dans
  `FALLBACK_MODEL_ROLES`
- Tests dédiés : `test_fallback_reasoning_to_light`,
  `test_task_score_reasoning`, `test_reasoning_fallback`

**Ce qui est vrai** : aucun agent ne **cible** ces rôles via un
`select(role="reasoning")` explicite. Ils sont sélectionnés
**automatiquement** par scoring et fallback.

**Action** : notes de `config/models.json` corrigées pour refléter la
réalité (elles disaient « non utilisé / gardé pour extension future »,
ce qui était faux).

**Commit** : (à compléter)

---

### #21 — `write_file` + review : auto-approve systématique

**Statut** : ✅ **Résolu** (2026-10-09) — commit `92d371a`

**Constat après audit** : le reviewer auto-approuvait **tous** les
`write_file` via 2 triggers indépendants :
1. `AUTO_APPROVE_TOOLS` dans `reviewer/constants.py` (le tool
   `write_file` était whitelisté)
2. `_signal_file_creation` dans `reviewer/signals/result_signals.py`
   (signal `"File written"`)

**Solution** : distinction création vs écrasement.
- `tools/system/write_file.py` : capture `existed_before` **avant**
  `write_text()`, l'expose dans le `ToolResult.metadata`
- `handlers/edit/tools/write_file.py` : propage `existed_before`
  dans le JSON `last_result` (`build_success` + `build_legacy`)
- `reviewer/signals/result_signals.py` : `_signal_file_creation`
  n'auto-approuve plus si `existed_before=True`
- `reviewer/constants.py` : retire `"write_file"` de
  `AUTO_APPROVE_TOOLS`

**Comportement final** :
- `write_file` créant un nouveau fichier → auto-approve (rapide)
- `write_file` écrasant un fichier → review LLM réelle

**Tests** : `test_auto_approve_write_file.py` (7 tests).
Chaîne complète validée : création → auto, écrasement → review,
legacy (pas de flag) → auto (compatibilité).

---

## #22 — Multi-fichiers + validation qualité (Phase B)

**Date** : 2026-10-10
**Statut** : ✅ Résolue (v0.7.2)
**Priorité** : 🟢

### Objectif initial

Permettre à ForgeCode de refactoriser un projet multi-fichiers
tout en maintenant la qualité (lint, complexité, tests).

### Réalisé (Phase B, 7 paliers)

- ✅ **P1** : tool `run_pylint` (JSON structuré, 17 tests)
- ✅ **P2** : tool `run_xenon` (radon cc --json, 27 tests)
- ✅ **P3** : `QualityGateConfig` (BaseSettings, 3 modes, 27 tests)
- ✅ **P4** : `quality_gate.py` + intégration pipeline patch
  (off/warn/strict, 13 tests)
- ✅ **P5** : tâche benchmark `refactor_split` (monolithe C → 3 fichiers
  propres, 11 tests)
- ✅ **P6** : dimension qualité dans le scorer (25% opt-in, 27 tests)
- ✅ **P7** : rapport enrichi (alertes 🔴🟡, colonnes Pylint Δ)

### Reste à faire (hors Phase B)

- [ ] Mesurer objectivement l'apport ForgeCode sur `refactor_split`
  avec 2-3 modèles (bench à lancer manuellement)
- [ ] Étendre le bench : `refactor_extract_class`, `refactor_move_function`
- [ ] Mémoires persistantes (préférences seuils, exceptions qualité)
- [x] Split des fichiers > 500 lignes (voir #35)

---

## Bugs mineurs / observations

### Test `test_deserializes_json_string` supprimé

**Contexte** : ce test validait un effet de bord accidentel de
`_log_context_before` (désérialisation de `metadata["patch"]`).
La désérialisation est la responsabilité du consommateur (reviewer),
pas du logger.

**Décision** : test supprimé, comportement conservé (désérialisation
faite par le reviewer dans son handler).

---

## #24 — Pipeline multi-fichiers (extract_to_file)

**Statut** : ✅ Résolu (2026-10-10) — commit `5a954cb`
**Priorité** : 🔴 Critique

### Constat

Le pipeline de refactoring multi-fichiers échouait :
- Le planner générait `generate_patch_from_instructions` avec `path=null`
- Le tool rejetait avec "No path provided"
- Rollback systématique

### Découverte

Les LLM locaux 14B (qwen2.5:14b ET qwen2.5-coder:14b) ont un biais
profond pour `generate_patch_from_instructions`. Ils **ignorent** les
instructions du prompt système, même avec des exemples explicites.

Test : modification du prompt `planner_agent.md` + description ultra-stricte
de `refactor_split.json` → **même résultat** (le LLM ignore).

### Solution — Deux niveaux

**Niveau 1 — Tool dédié** :
- `extract_to_file` : nouveau tool pour créer un fichier à partir
  d'un autre (lecture + LLM + écriture)
- `args.py`, `errors.py`, `prompt_builder.py`, `tool.py`
- Handler EDIT dédié qui écrit le contenu retourné par le tool
- 40 tests + 5 handler

**Niveau 2 — Filet de sécurité déterministe** :
- `steps_cleanup.clean_wrong_extract_steps` : détecte les steps
  mal routés (`generate_patch_from_instructions` avec `path=None`)
- Corrige automatiquement en `extract_to_file` avec source/target
  déduits des instructions / user_input
- Accumulation itérative des targets (évite les collisions)

### Résultat

Bench v13 : plan complet, 4 fichiers créés, aucune alerte.

---

## #25 — Scoring multi-fichiers

**Statut** : ✅ Résolu (2026-10-10) — commit `5d6bdc5`
**Priorité** : 🔴 Critique

### Constat

`find_solution_in_workspace` cherchait **UN fichier** (solution.py
ou similaire). Pour `refactor_split` (3 fichiers), il retournait vide
→ `score_final < 0.5`.

### Solution

- `workflow_orch.py` :
  - `find_all_files_in_workspace()` : collecte tous les .py non-récursif
  - `_format_multi_files_for_scoring()` : concatène pour le scoring
  - `_extract_solution()` : helper d'extraction multi/mono-fichiers
- `sandbox.py` :
  - `run_code_sync` / `run_code` acceptent `extra_files: dict[str, str]`
  - Écriture des extra_files dans le tmpdir à côté de solution.py

### Résultat

Bench v19 : `score_final` **0.46 → 0.86**, **0 alerte**.

---

## #26 — Quality gate sur extract_to_file

**Statut** : ✅ Résolu (2026-10-10) — commit `f2122cb`
**Priorité** : 🟡 Moyenne

### Constat

Le handler `extract_to_file` écrivait directement le fichier créé
sans déclencher le quality gate. Aucune vérification pylint/xenon.

### Solution

- `ExtractToFileHandler._run_quality_gate()` :
  - Lit `QualityGateConfig` via `get_quality_config()`
  - Skip si mode `off`
  - Appelle `run_quality_gate([target])`
  - Stocke le résultat dans `meta['quality_gate']`
  - Retourne une erreur si mode `strict` + échec
- 5 tests (off / warn / strict pass / strict fail / crash)

### Résultat

Bench v20 : quality gate s'active sur `models.py` et `utils.py`.

---

## #28 — Prompt refactoring dans l'extraction

**Statut** : ✅ Résolu (2026-10-10) — commit `77fc2a0`
**Priorité** : 🟡 Moyenne

### Constat

Le prompt `extract_to_file` demandait « extraire » sans demander
« nettoyer ». Le LLM copiait le code tel quel, y compris ses défauts
(multiple-statements, manque de docstrings, complexité).

### Solution

Prompt enrichi avec :
- Section **REFACTOR** (6 règles a→f)
- 3 few-shot exemples (extraction, refactoring, split complexité)
- Checklist finale avec **quality bar** explicite
- Rappel dans le user prompt (redondance)

### Résultat

Bench v22 :
- `utils.py` : pylint **7.78 → 10.00** (5 multiple-statements corrigés)
- `models.py` : pylint 6.x → **9.81** (une seule issue restante)
- Taille +63% (le LLM ajoute docstrings + types)

### Découverte

Le LLM 16B suit les refactorisations **mécaniques** (multiple-statements,
docstrings, types) mais **PAS** les refactorisations **structurelles**
(split de fonctions complexes).

---

## #28-C — Tool auto_refactor déterministe

**Statut** : ✅ Résolu (2026-10-10) — commit `5c8026f`
**Priorité** : 🔴 Critique

### Constat (dette #28)

Le LLM ne réduit pas la complexité cyclomatique. Il faut un tool
**déterministe** qui fait le split sans dépendre du LLM.

### Solution

Nouveau tool `auto_refactor` :
- `analyzer.py` : détection AST (rank radon + pattern guards+corps)
- `splitter.py` : génération du code refactoré (guards + helper)
- `tool.py` : façade (lecture + analyse + split + retour)
- Handler EDIT : écriture + quality gate
- 35 tests + 5 handler + 4 steps_cleanup

Pattern détecté v1 :
- Guards : `if cond: return X` consécutifs en début de fonction
- Setup : assignations simples avant les guards (nouveau)
- Corps : ≥ 3 statements après les guards

### Résultat

Bench v24-v26 :
- `Split User.is_valid (rank C, cc=15)` → `_is_valid_check` (cc=11)
- Plan complet, 4 fichiers créés, finish
- 🎉 Aucune alerte

---

## #29-bis — Split en cascade ✅ Résolu

**Statut** : ✅ Résolu (2026-10-10)
**Effort initial estimé** : 1-2h

### Problème initial

Le split niveau 1 (`is_valid` → `_is_valid_check`) laissait
`_is_valid_check` à cc=11 (rank C) car le pattern "guards consécutifs"
ne détectait pas les setups interleaved entre guards.

### Résolution

- Nouveau pattern "régions" (fallback dans `analyze_function`)
- Détection des régions = setup + jusqu'à 2 guards
- Héritage transitif : chaque région recalcule ses setups hérités
- `_is_valid_check` (cc=11) → 4 helpers `_check_N` (rank A)

### Tests ajoutés

- `test_analyzer.py::TestRegionsPattern` (3 tests)
- `test_splitter.py::TestSplitRegions` (5 tests, dont exécution)
- **+9 tests au total**

### Vérifications

- Bench `refactor_split` : 🎉 Aucune alerte
- Pylint : 10.00/10
- Pyright : 0 erreur
- Pytest : 2601 passed

### Dette résiduelle

- **#29-ter** : redondance des setups hérités dans les helpers
  (chaque helper recalcule ses dépendances). Acceptable pour
  l'instant, optimisation possible en factorisant les setups
  communs dans une méthode `_setup()` partagée.

---

## #30 — Superfluous-parens

**Statut** : ✅ Résolu (vérifié 2026-10-10, bench `refactor_split`)
**Découvert** : 2026-10-10 (bench v24)
**Résolu** : commits `5c8026f` + `06d235d` + `71b8cc9` (#29/30)

### Résolution

- ✅ `normalize_ast()` nettoie les parenthèses superflues (vérifié unitairement)
- ✅ `AutoRefactorArgs.normalize` contrôle l'activation (défaut False)
- ✅ La tâche `refactor_split` active `normalize=true` (étapes 3 et 5)
- ✅ Le bench est vert, sans alerte, `models.py` et `utils.py` passent le quality gate
- ✅ Test de non-régression ajouté : `test_normalize_only_no_split_marks_changed`

### Ancienne hypothèse (obsolète)

~~La normalisation n'était appliquée qu'en cas de changement~~ — le code
applique déjà `_normalize_if_needed` inconditionnellement quand `args.normalize=True`,
et `_build_metadata` retourne `changed=True` si `new_source != source`
(cas normalize-only inclus). Le corner case décrit ne se reproduit plus.

---

## #31 — Bench multi-modèles : imports croisés + score granulaire

**Statut** : ✅ Résolu (2026-10-10) — commit `8f2fd84`
**Priorité** : 🔴 Critique (bench non discriminant)

### Contexte

Après Phase B (#22), on a lancé un bench multi-modèles sur
`refactor_split` (Qwen 2.5 Coder 7b / 14b / 32b) pour mesurer
objectivement l'apport de ForgeCode.

**Constat initial** : les 3 modèles obtenaient **exactement le même
score** (0.513), malgré des tailles de code différentes. Le bench
n'était pas discriminant.

### Diagnostic

**3 bugs empilés** :

**#31-a — Prompt incomplet (`refactor_split.json`)** :
L'étape 4 (`extract_to_file` pour `utils.py`) demandait uniquement
`from re import sub`, alors que `validate_user` utilise le type
`User` (défini dans `models.py`) :

```python
def validate_user(user: User | None) -> bool:   # ← User non importé
    ...
```

**Conséquence** : `import utils` plante avec `NameError: name 'User'
is not defined` → **7 tests externes sur 17 échouent**.

**#31-b — Scorer binaire** :
`external_passed: bool` = tout ou rien. 7 tests ratés sur 17 → 0 sur
**40% du score** (au lieu de 0.41 si granulaire).

**#31-c — 32b non viable** :
`qwen2.5-coder:32b` (21 GB) déborde la RTX 3060 12 GB → Ollama
splitte **50/50 CPU/GPU** → 503 server busy sur timeout.

### Solution

**Fix #31-a — Prompt** :
Ajouter `from models import User` dans les instructions de l'étape 4 :

```json
"instructions": "The 5 utility functions... Include imports:
from re import sub, and from models import User (required for
the validate_user type hint)."
```

Ajout aussi d'une section `IMPORTS NOTE` dans la description.

**Fix #31-b — Scorer granulaire** :
- `SandboxResult.external_score: Optional[float]` — ratio [0, 1]
- `_parse_external_score()` — parse la sortie pytest (`17 passed, 7 failed`)
- `_score_external_tests()` — utilise `external_score` si dispo,
  fallback binaire sinon

### Résultat

**Bench multi-modèles final** (3 runs par modèle) :

| Modèle | Avant | Après | `external_passed` | Verdict |
|---|---|---|---|---|
| `qwen2.5-coder:7b-instruct` | 0.513 | **0.913** | ✅ True | 🥇 Recommandé |
| `qwen2.5-coder:14b-instruct-q4_K_M` | 0.513 | **0.913** | ✅ True | 🥈 Alternative |
| `qwen2.5-coder:32b-instruct-q4_K_M` | 0.513 | **0.913** (avec préchargement) | ✅ True | 🚫 À éviter |

**Score +0.400 par modèle.**

**Le 32b n'est pas viable** sur RTX 3060 12 GB (50/50 CPU/GPU,
5× plus lent, 503 Ollama).

### Tests ajoutés

- `test_scorer.py::TestScoreExternalTestsGranular` (6 tests)
- `test_sandbox.py::TestExternalScoreGranular` (4 tests)
- **+10 tests**

### Vérifications

- Bench `refactor_split` : 🎉 Aucune alerte
- Pylint : 10.00/10
- Pyright : 0 erreur
- Pytest : **2611 passed**

---

## #31-bis — `quality_metrics` non alimentées dans le bench

**Statut** : ✅ Résolu (2026-10-13)
**Priorité** : 🟡 Moyenne

### Contexte

Le scorer agentique supporte une dimension **qualité** (poids
`WEIGHT_QUALITY=0.25`, opt-in via `expected.quality`), et
`QualityMetrics` implémente toute la logique (score, delta pylint,
complexité xenon). Mais **rien n'alimentait `task["_quality_metrics"]`** :
le runner passait la tâche au scorer sans ces métriques → score
qualité = 0 → poids inactif.

### Cause

`workflow_orch/runner.py::_score_and_finalize` construisait
`task_for_score` avec `_generated_tests`, `_reviewer_verdict` et
`_meta_agents`, mais **omettait `_quality_metrics`**.

### Fix

Nouveau module `workflow_orch/quality_measure.py` :

- `measure_quality(tools, workspace, files)` : mesure pylint (moyenne
  des scores par fichier) et xenon (rang max) via les tools
  `run_pylint` / `run_xenon`.
- `list_quality_files(task)` : retourne `expected.quality.files`
  ou `[]` (rétrocompat stricte : pas de fallback sur `initial_files`).
- `build_quality_metrics(before, after)` : construit le dict
  `_quality_metrics` (ou None si aucune donnée).

Intégration dans `runner.py` :

1. Mesure **avant** le workflow (sur les fichiers `expected.quality.files`).
2. Mesure **après** le workflow (sur les mêmes fichiers, désormais créés).
3. Injection de `_quality_metrics` dans `task_for_score` (chemins
   normal ET erreur).

### Règles d'agrégation

| Métrique | Agrégation | Justification |
|---|---|---|
| Pylint | **Moyenne** des scores par fichier | Vue d'ensemble de la qualité |
| Xenon | **Rang max** (le pire) | Un seul fichier complexe suffit à dégrader |

### Rétrocompat stricte

Si `task["expected"]["quality"]` est absent → `list_quality_files`
retourne `[]` → `measure_quality` retourne `(None, None)` →
`build_quality_metrics` retourne `None` → `_quality_metrics` non
injecté → comportement **strictement identique** à avant le fix.

### Tests

+22 tests dans `tests/benchmarks/agentic/test_quality_measure.py` :
- `list_quality_files` : 6 cas (dont rétrocompat)
- `_max_rank` : 5 cas
- `build_quality_metrics` : 4 cas
- `measure_quality` : 7 cas (dont crashs simulés, absence de tools)

**Résultat** : 2638 passed, pylint 10/10, pyright 0.

---

---

## #29-ter — Redondance setups hérités dans auto_refactor

**Statut** : ✅ Résolu (2026-10-13)
**Priorité** : 🟢 Basse

### Contexte

Après #29-bis (split par régions), les setups hérités étaient
recalculés dans chaque helper `_check_N` qui les utilisait. La
doc mentionnait une possible optimisation.

### Mesure préalable

Sur le cas de référence `_IS_VALID_CHECK_SOURCE` :
- 4 régions détectées
- `parts = self.email.split('@')` apparaissait 3× (2 duplications)
- `local, domain = parts` apparaissait 2× (1 duplication)
- **Total : 3 lignes dupliquées**

Sur les tâches du bench (`refactor_split`, `refactor_complex_class`,
`extract_class_with_decorators`) : aucun pattern régions détecté
(fonctions déjà à rank B).

### Décision : fixer le pattern à la source

Bien que la duplication actuelle soit mineure (3 lignes), le pattern
se propage : toute future fonction rank C générera de la duplication
proportionnelle à sa taille. Choix de fixer le pattern dès
maintenant.

### Fix

Approche **paramètres** :

1. Les setups partagés sont calculés UNE SEULE FOIS dans la fonction
   principale.
2. Chaque helper reçoit en paramètres les noms dont il a besoin.
3. Zéro duplication entre helpers.

**Exemple** :
```python
# Avant (dupliqué)
def _check_3(self):
    parts = self.email.split('@')      # ← dupliqué
    local, domain = parts              # ← dupliqué
    ...

# Après (optimisé)
def _is_valid_check(self):
    parts = self.email.split('@')      # calculé 1×
    local, domain = parts              # calculé 1×
    if not self._check_3(domain):      # paramètre explicite
        return False

def _check_3(self, domain):
    ...

---

## #32 — `StepsCleanup` inverse source/target

**Statut** : 🟡 Fix temporaire (2026-10-10) — commit à venir
**Priorité** : 🟡 Moyenne

### Contexte

Sur la nouvelle tâche `refactor_complex_class` (3 `extract_to_file`
depuis un même fichier `shapes.py`), le bench échouait systématiquement
avec :

```
ERROR 🚨 [EXECUTOR] Result: '{"success": false,
  "error": "Source file does not exist: base.py"}'
```

### Cause

`StepsCleanup` corrige les steps `generate_patch_from_instructions`
mal routés en `extract_to_file`. Il infère `source` et `target` via
`_extract_source` / `_extract_target` qui cherchent des `.py` dans
les **instructions**, puis en fallback dans le **user_input**.

**Problème** : quand les instructions ne mentionnent pas de `.py`
(cas `refactor_complex_class`), `_extract_source` tombe sur le
`user_input` qui contient **tous les noms de fichiers**
(`shapes.py`, `base.py`, `shapes_impl.py`, `factory.py`).

Il retourne `base.py` (le 1er matché dans le texte). Puis
`base.py` est **propagé** comme `source` pour les 3 étapes
(via `used_targets` qui confond les notions).

**Conséquence** : les 3 `extract_to_file` échouent avec
`"Source file does not exist: base.py"`.

### Fix temporaire (appliqué)

Ajouter dans les instructions :

- Un préfixe `SOURCE FILE: <source>.py.`
- Une phrase `Extract from <source>.py ...`
- Une section `CRITICAL — SOURCE FILE` dans la description

**Résultat** : `_extract_source(instructions)` trouve `shapes.py`
**avant** le fallback `user_input`.

**Score** : 0.510 → **0.910** sur `refactor_complex_class`.

### Fix propre (#32-bis) — ✅ Résolu (2026-10-13)

**Approche retenue** : distinction automatique cascade vs
extraction multiple par analyse du texte.

Les cibles sont **inférées du user_input** via `_infer_targets_from_text`
(patterns `into/vers/dans` avec séparateurs `, and et puis \s`),
puis **exclues des candidats source** dans `_extract_source`.

**Fichiers modifiés** :
- `steps_cleanup/extraction.py` : +`_INTO_LIST_PATTERN`,
  +`_infer_targets_from_text`, `_extract_source` accepte
  `excluded_targets`.
- `steps_cleanup/extract_fix.py` : union
  `used_targets | inferred_targets` dans `fix_wrong_extract_step`.

**Tests** : +5 (`TestCascadeVsMultipleExtraction`).
**Résultat** : `2616 passed`, pylint 10/10, pyright 0.

---

## #33 — Mesure de puissance n'englobait pas le LLM

**Statut** : ✅ Résolu (2026-10-11)
**Priorité** : 🟡 Moyenne

### Contexte

Implémentation de la mesure d'énergie dans le bench (NVML GPU + TDP CPU).
La mesure retournait `0.01 Wh / 0.3s` au lieu de `1.08 Wh / 20s`.

### Cause

Le `measure_power` (context manager) finalise ses calculs dans le
`finally` du `@contextmanager`. Or, `score_workflow` était appelé
**avant** la sortie du `with`, donc lisait `power_total.total_wh = 0.0`.

```python
with measure_power() as power_total:
    ...
    task_for_score["_total_power_wh"] = power_total.total_wh   # ← 0.0
    score = score_workflow(steps, task_for_score)              # ← score avec 0.0
# ICI seulement power_total.total_wh est calculé
```

### Solution

Modifier `score` **après** le `with` :

```python
with measure_power() as power_total:
    ...
    score = score_workflow(steps, task_for_score)
# ← Sortie du with : power_total.total_wh est prêt

score.total_power_wh = power_total.total_wh
score.power_details = power_total.to_dict()
```

### Résultat

- **Avant** : 0.01 Wh / 0.3s (sandbox uniquement)
- **Après** : 1.08 Wh / 20s (workflow complet)

### Tests

- `pytest tests/benchmarks/agentic/test_harness.py` (1 test shape)
- `pytest tests/benchmarks/agentic/test_sandbox.py` (1 test shape)
- `pytest tests/benchmarks/agentic/test_scorer.py` (1 test shape)

---

## #34 — `async_conversion` échoue sur le 7b

**Statut** : 🟢 Dette ouverte (2026-10-11)
**Priorité** : 🟢 Basse

### Contexte

La tâche `async_conversion` (convertir une fonction sync en async)
échoue avec le 7b à **0.587**.

### Symptôme

```
sync_processor.py:5
    await asyncio.sleep(0.1)
    ^^^^^^^^^^^^^^^^^^^^^^^^
SyntaxError: 'await' outside async function
```

**Le LLM a écrit `await` dans une fonction `def` (non-async).**

### Tentatives de fix

1. **Prompt initial** : `async def process_items(...)` → échoue
2. **Prompt enrichi** : code de référence exact → échoue
3. **Prompt ultra-explicite** : ❌/✅ pour illustrer → échoue

**Le 7b ne maîtrise pas `async def`** malgré un prompt très guidé.

### Hypothèses

- **Limite du 7b** : raisonnement de niveau 2 (`await` → nécessite `async`)
- **Possible discrimination** : le 14b ou 32b pourrait passer

### Décision

**Garder la tâche** pour le bench complet (3 modèles) :
- Si 14b/32b passent → preuve que les gros modèles sont meilleurs
- Si tous échouent → limite des LLM locaux

**Alternative** : supprimer la tâche si aucun modèle ne passe.

---

## #35 — Split des fichiers > 500 LOC + xenon B partout

**Statut** : ✅ **Résolu** (2026-10-13) — commits `cbda603` → `4994ffd`

### Contexte

Le projet avait accumulé de la dette de maintenabilité :
- 19 blocs en rank C (xenon `--max-absolute B` échouait)
- 6 fichiers > 500 LOC listés dans la section « Fichiers à scinder »
- En réalité 10 fichiers supplémentaires > 400 LOC découverts
  pendant le chantier

Objectif : ramener tous les blocs sous le rank B et splitter les
fichiers > 500 LOC.

### Méthode

Pour chaque fichier :

1. Analyse des responsabilités
2. Découpage en sous-modules (ou découpe de fonctions)
3. `__init__.py` réexporte l'API publique (compat imports externes)
4. Ajustement des tests si des privés sont importés
5. Validation (`pytest && make lint && make complexity`)
6. Commit par fichier

### Fichiers transformés en packages (9)

| Fichier | LOC | Package | Modules |
|---|---|---|---|
| `benchmarks/agentic/report.py` | 746 | `report/` | 6 |
| `benchmarks/agentic/scorer.py` | 700 | `scorer/` | 7 |
| `benchmarks/agentic/workflow_orch.py` | 736 | `workflow_orch/` | 8 |
| `benchmarks/agentic/harness.py` | 617 | `harness/` | 7 |
| `benchmarks/agentic/run.py` | 572 | `run/` | 8 |
| `benchmarks/agentic/sandbox.py` | 457 | `sandbox/` | 7 |
| `benchmarks/simple/scorer.py` | 457 | `scorer/` | 8 |
| `tools/system/auto_refactor/analyzer.py` | 833 | `analyzer/` | 8 |
| `agents/orchestrator/planner_flow/steps_cleanup.py` | 537 | `steps_cleanup/` | 5 |

### Fichiers découpés en fonctions (7)

- `benchmarks/agentic/workflow_llm.py` (`_run_sandbox_with_retries`)
- `benchmarks/ranking/run.py` (`main`)
- `benchmarks/simple/harness.py` (`CellSummary.finalize`)
- `benchmarks/simple/report.py` (`_aggregate_by_backend`)
- `agents/specialized/reviewer_strict.py` (`ReviewerStrictAgent.run`)
- `chat/commands/system_commands.py` (`SystemCommands.auto`)
- `tools/system/auto_refactor/splitter.py` (`_render_regions_split`)

### Pièges rencontrés et résolus

1. **Imports de privés par les tests** (6 cas) → réexport dans
   `__init__.py` (`_fmt_delta`, `_score_external_tests`, `_truncate`,
   `_try_parse_json`, `_count_complexity`,
   `_format_multi_files_for_scoring`).
2. **Patches `unittest.mock` cassés par le split** (4 cas) → adaptation
   du chemin du patch vers le sous-module où le nom est utilisé
   (`bootstrap.load_models_from_config`,
   `orchestration.{build_llm,unload_llm,build_orchestrator}`,
   `llm_mode.{run_benchmark_agentic,save_report}`).
3. **Chemins relatifs `Path(__file__)`** (2 cas) → `.parent.parent`
   dans `report/constants.py` et `workflow_orch/constants.py`.
4. **Nommage pytest** (2 cas) : `tests.py` → `generator.py`,
   `tests_norm.py` → `normalization.py`.

### Résultat

| Métrique | Avant | Après |
|---|---|---|
| Blocs C (xenon) | 19 | **0** |
| Tests | 2611 | 2611 |
| Pylint | 10.00 | 10.00 |

`make complexity` passe pour la première fois sans aucune erreur.

### Impact

- **Zéro régression** : 2611 tests passent, comportement inchangé.
- **Compat API** : tous les imports externes inchangés grâce aux
  `__init__.py` des nouveaux packages.
- **Maintenabilité** : les modules font < 250 LOC, responsabilités
  explicites.

---

## ~~Dette Xenon post-v0.7.0~~ — ✅ Résolue (2026-10-13, voir #35)

**Date** : 2026-10-03
**Priorité** : 🟡 (partiellement résolu)

### Constat

Après la refonte v0.7.0, `make complexity` échoue avec **15 blocs hors seuil B**
(le récap initial en mentionnait 4 — le `tail -5` masquait 11 blocs).

### Audit

Voir `docs/QUALITY.md` pour l'audit complet.

- **1 F critique** : `agentic/report.py:compute_alerts` (24 variables locales)
- **2 vrais problèmes** : `agentic/harness.py:finalize` (D), `system_commands.py:auto` (E)
- **12 faux positifs** : orchestrateurs, parsers, scorers, dataclasses (C)

### Actions

- ✅ Corrigé : `agentic/report.py:compute_alerts` (F → **disparu**, 9 helpers `_alert_*`)
- ✅ Corrigé : `agentic/harness.py:finalize` (D → C)
- ✅ Corrigé : `system_commands.py:auto` (E → C)
- ✅ Corrigé : `simple/harness.py:finalize` (E → C) + `run_benchmark` + `CellSummary`
- 📄 Documenté : 14 C acceptés dans `docs/QUALITY.md`

### Décision

- Ne **pas** relever le seuil Xenon (rester à B).
- **Accepter** que `make complexity` reste rouge tant que les 14 C ne sont pas refactorés.
- **Planifier** un refactor des 14 C si nécessaire (2-3 sessions).

### Leçon

Toujours utiliser `make complexity 2>&1 | grep ERROR` (pas `tail -5`) pour voir
la liste complète des blocs hors seuil.

### Résolution finale (2026-10-13)

Les 14 C documentés comme « acceptés » dans `docs/QUALITY.md` ont
tous été résolus par le chantier #35 :

- **19 blocs C → 0**
- `make complexity` passe sans erreur

Voir #35 pour le détail du chantier (16 fichiers refactorés,
9 packages créés).

---

## ~~Fichiers à scinder (> 400 lignes)~~ — ✅ Résolue (2026-10-13, voir #35)

**Date** : 2026-10-03
**Priorité** : 🟡

> ⚠️ **Section historique** — Résolue par le chantier #35.
> Les 6 fichiers listés ci-dessous ont tous été splittés ou
> découpés. Voir #35 pour le détail. Conservée pour référence
> historique.

### Constat

10 fichiers dépassent 400 lignes, dont 5 dépassent 500 lignes. La règle
habituelle est : **> 500 lignes = à scinder**, **300-500 = à surveiller**.

| Fichier | Lignes | Priorité | Cible |
|---|---|---|---|
| `chat/commands/system_commands.py` | 676 | 🟡 | `chat/commands/system/` (help, auto, reset, save) |
| `benchmarks/agentic/report.py` | 668 | 🟡 | `benchmarks/agentic/report/` (alerts, aggregation, markdown, persistence) |
| `benchmarks/agentic/run.py` | 559 | 🟡 | `benchmarks/agentic/run/` (cli, execute_llm, execute_orch) |
| `benchmarks/agentic/harness.py` | 543 | 🟡 | `benchmarks/agentic/harness/` (cell, run, orchestration) |
| `benchmarks/agentic/workflow_orch.py` | 490 | 🟢 | à surveiller |
| `tools/git/git_commit.py` | 485 | 🟢 | `tools/git/commit/` (message, exec, hooks) |
| `chat/ui/state_factory.py` | 459 | 🟢 | à surveiller |
| `benchmarks/simple/scorer.py` | 457 | 🟢 | à surveiller |
| `benchmarks/agentic/roles.py` | 452 | 🟢 | à surveiller |
| `agents/orchestrator/base.py` | 437 | 🟢 | à surveiller |

### Découpage proposé (exemple `report.py`)

```text
benchmarks/agentic/report/
├── __init__.py         # Réexporte l'API publique
├── alerts.py           # Alert, helpers, compute_alerts
├── aggregation.py      # aggregate_by_spec, aggregate_by_task
├── markdown.py         # render_markdown
└── persistence.py      # save_report, _build_json_payload
```

### Effort

- `report.py` : 1-2h
- Les 4 autres > 500 lignes : 1h chacun
- Total : ~6h

### Priorité

🟡 (pas bloquant). À faire en **R4 (packaging)** ou après la Phase 6.

---

## Priorités globales

| Effort | Priorité | Dettes |
|---|---|---|
| 5-9h | 🟡 | **#36** (B.5.4 : `/run` react/auto) |
| — | 🟢 | #34 (limite modèle async_conversion) |

**Recommandation** :
- **#36** (B.5.4) est la seule dette **fonctionnelle** ouverte. À planifier
  dans une session dédiée (5-9h).
- **#34** reste non bloquant (limite du modèle 7b sur `async_conversion`,
  décision après bench multi-modèles).
- Toutes les autres dettes benchmark (#3, #8, #9, #20, #21, #22, #24-33, #35)
  sont fermées.

---

## Historique

- **2026-12-12** : **v0.9.1 — Phase TUI clôturée**.
  - CI `prompt_toolkit` corrigée (extra `[tui]`, commits `0615e11`, `07ad21c`).
  - `serialization.py` rank C → A (registry, commit `0615e11`).
  - `test_serialization.py` (19 tests, commit `2ad4f97`).
  - `docs/TUI.md` (501 lignes, commit `1ca18b6`).
  - `docs/screenshots/` placeholder (commit `bae61a2`).
  - Tests commandes (40 tests, commit `a6c6d29`).
  - **Dette #36** ajoutée : B.5.4 (`/run` react/auto, 5-9h).
  - **3485 tests** (estimation), pyright 0, pylint 10/10, xenon OK.
- **2026-10-13** : **#29-ter résolu** — setups partagés passés en
  paramètres dans `auto_refactor`. Zéro duplication entre helpers.
  `splitter.py` (590 LOC) splitté en package (`common`, `classic`,
  `regions`). +4 tests. 2642 passed, pylint 10/10.
  sur 15 fichiers. Commit `84d6bff`.
- **2026-10-13** : **#31-bis résolu** — alimentation des
  `quality_metrics` dans le bench agentique. Nouveau module
  `quality_measure.py`, intégration avant/après workflow,
  +22 tests. 2638 passed, pylint 10/10.
- **2026-10-13** : **#10 et #32-bis résolus** — newline finale
  standardisée (`84d6bff`), StepsCleanup distingue cascade vs
  extraction multiple. +5 tests, 2616 passed, pylint 10/10.
- **2026-10-13** : **#35 résolu** — chantier « Xenon B partout ».
  16 fichiers refactorés, 9 packages créés, 19 blocs C → 0.
  `make complexity` passe pour la première fois sans erreur.
  2611 tests, pylint 10.00/10. Commits `cbda603` → `4994ffd`.
- **2026-10-11** : #33 résolu (mesure de puissance englobe le LLM).
  Ajout de la mesure d'énergie (NVML GPU + TDP CPU).
- **2026-10-10** : **Phase B terminée** (quality gate). Tools `run_pylint`
  + `run_xenon`, config `QualityGateConfig`, intégration pipeline patch,
  tâche `refactor_split`, dimension qualité dans le scorer, alertes
  rapport 🔴🟡. Dette #22 fermée. 2459 tests, pylint 10/10, pyright 0.
- **2026-10-09 (suite)** : #9 résolue — LLM factice pour tester
  l'orchestrateur en CI. 7 nouveaux tests <1s, aucune modification
  du code prod (injection via `OrchestratorConfig.model_manager`).
  2321 tests au total. Commit (à compléter).
- **2026-10-09** : #21 (write_file écrasement → review LLM) et #8
  (mode llm-prod + triangulation). Triangulation : `llm` ✅ vs
  `llm-prod` ❌ → les prompts prod ne sont pas autonomes. 2314 tests,
  pylint 10/10, pyright 0. Commits `92d371a`, `24a09b0`.
- **2026-10-08** : #3 résolue — `canonical_id` + jointure
  `(canonical_id, backend, device)`. Sortie JSON du benchmark simple
  (prérequis). 2292 tests, pylint 10/10, pyright 0. Commit `4bf7fbe`.
- **2026-10-07** : audit #20 — description initiale inexacte, rôles
  `reasoning`/`reasoning_light` actifs en scoring/fallback. Notes de
  `config/models.json` corrigées. Dette fermée sans modification de code.
- **2026-10-04** : Phase 5 polish — deadlock reviewer, post_handler no-op,
  normalisation patch, pre_generation cascade. 6 bugs résolus (#13-18).
  5 tests anti-régression. Logs bench 100% propres. 2284 tests.
- **2026-10-03** : audit Xenon complet (15 blocs), correction du F
  `compute_alerts`, correction des D/E `harness.finalize` et `auto`.
  Ajout de `docs/QUALITY.md`. Ajout de la section « Fichiers à scinder ».
- **2026-10-03** : récap refonte v0.7.0 (R0-R3.5), 2288 tests, 10.00/10 pylint.

---

## Phase 6 — Qualité des agents (v0.7.1)

**Date** : 2026-10-03
**Priorité** : ✅ Résolu

### Constat initial

4 agents non sollicités :

- DebuggerAgent (0%)
- ReviewerAgent (auto-approuve)
- ArchitectAgent (jamais utilisé)
- AnalysisAgent (jamais appelé)

### Diagnostic

Voir `docs/DIAGNOSTIC_AGENTS.md`.

### Corrections

| # | Correction | Commit |
|---|---|---|
| 5 | Mismatch clé reviewer (`review` vs `review_result`) | `e7ab81d` |
| 1 | Reviewer automatique après edit | `6c4da76` |
| 4 | Architect sur plan complexe (> 8 steps) | `6c4da76` |
| 3 | Prompt planner enrichi (analysis) | `392b363` |

### Impact

- ✅ Tests : 2275 passed
- ✅ Lint : 10.00/10
- ✅ Benchmark orch : OK
- ✅ 4 agents correctement sollicités
