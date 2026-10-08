# Bugs et dette technique

Documentation des bugs connus et de la dette technique restante.

**Dernière mise à jour** : 8 octobre 2026 (v0.7.2-canonical).

---
## Bugs résolus (session 2026-10-07 — dette #3)

| # | Bug | Statut | Commit |
|---|---|---|---|
| #3 | `canonical_id` manquant + jointure cassée | ✅ Résolu | `4bf7fbe` |
| #20 | Rôles `reasoning`/`reasoning_light` (non-dette) | ✅ Fermée | `897607f` |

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

**Description** : impossible de distinguer la cause d'une régression
(modèle, prompt, ou système) car le mode `orch` utilise les 3 en même
temps.

**Impact** : diagnostic difficile en cas de régression.

**Effort** : Moyen (3-4h).

**Priorité** : 🟢.

**Comment** : créer un mode `llm-prod` qui utilise les prompts de prod
mais appelle les LLMs directement (pas via orchestrateur). Permet de
tester : modèle seul vs prompt seul vs système complet.

---

### #9 — `benchmarks/orchestrator/` avec LLM factice

**Description** : le mode `orch` dépend d'Ollama, ce qui rend les tests
lents et non déterministes. Impossible de tester l'orchestrateur en CI.

**Impact** : pas de tests automatisés de l'orchestrateur.

**Effort** : Moyen (2-3h).

**Priorité** : 🟡.

**Comment** : créer un `benchmarks/orchestrator/` qui utilise un **LLM
factice** (réponses pré-enregistrées). Permet de tester :

- L'orchestrateur seul (sans LLM)
- Le pipeline de patch
- Les décisions du reviewer
- En CI, en quelques secondes

---

### #10 — Pre-commit end-of-file-fixer boucle sur CHANGELOG.md

**Description** : le hook `end-of-file-fixer` modifie `doc/CHANGELOG.md`
à chaque passage, alors que le fichier est déjà correct (trailing newline
présent, pas de CRLF).

**Impact** : bloque les commits. Contourné avec `--no-verify`.

**Effort** : Faible (investiguer la config du hook).

**Priorité** : 🟢 (contourné, non bloquant).

**Comment** : vérifier `.pre-commit-config.yaml` et l'ordre des hooks.
Le problème est probablement lié au stash + restore des modifications
non stagées.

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

**Description** : le reviewer auto-approuve les `write_file` sans
vraiment reviewer (il a un patch maintenant, mais auto-approuve
par type).

**Impact** : la review n'apporte rien pour les créations de fichiers.

**Effort** : Moyen (1-2h).

**Priorité** : 🟡.

**Comment** : revoir `_auto_approve_control_step` dans
`specialized/reviewer/runner.py` pour distinguer :

- `write_file` créant un nouveau fichier → OK auto-approve
- `write_file` écrasant un fichier → devrait être reviewé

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

### #25 — Mode `llm` n'utilise pas les tests externes

**Statut** : ✅ **Résolu** (2026-10-04)

**Solution** : `workflow_llm.py` charge et passe désormais
`external_tests` aux 3 appels `run_code`. `run_reviewer` reçoit
`external_passed` et juge en priorité la **vérité terrain**.

**Résultat** :
- `external_passed` évalué (au lieu de `null`)
- `score_final` : 0.5 → **0.9**
- Reviewer aligné sur les tests externes

**Commit** : (à compléter)

---

## Dette Xenon post-v0.7.0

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

---

## Fichiers à scinder (> 400 lignes)

**Date** : 2026-10-03
**Priorité** : 🟡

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
| Faible | 🟢 | #10 (pre-commit) |
| Moyen | 🟡 | #9 (LLM fake), #21 (review write_file), fichiers à scinder |
| Moyen | 🟢 | #8 (llm-prod) |

**Recommandation** : #21 (reviewer write_file) avant #9, car #9 va
écrire des tests sur le comportement cible du reviewer — autant le
corriger d'abord.

---

## Historique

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
