# Diagnostic Orchestrateur — Phase 3

Documentation des bugs corrigés, de l'architecture et des décisions
techniques pour le mode `orch` (AgentOrchestrator) du benchmark agentique.

**Dernière mise à jour** : 2026-10-13 (v0.8.6, post-#35).

> ⚠️ **Document en partie historique.** Le récit des bugs corrigés
> (sessions v0.5.8 → v0.7.1) est **conservé tel quel** car il documente
> des décisions techniques importantes (deadlock sémaphore, double
> traitement step review, etc.). Les métriques et les commandes ont
> été **mises à jour** en tête de doc pour refléter l'état actuel.

---

## État actuel (2026-10-13)

Le mode `orch` teste le **système ForgeCode complet** :

- `AgentOrchestrator` + agents de prod
- prompts de prod (`prompts/autonomous/*.md`)
- config `models.json` (1 LLM par rôle)
- écriture dans `workspace/`

**Métriques** :

- **2611 tests** (pytest)
- **pylint 10.00/10**
- **pyright 0 erreur**
- **xenon 0 bloc C** (dette #35 résolue le 2026-10-13)
- **12/13 tâches passent** en mode orch (seule `async_conversion` échoue, dette #34)

**Score moyen** : 0.893 (bench 7b, 13 tâches, v0.8.5)

---

## Vue d'ensemble

Le mode `orch` produit un `WorkflowResult` par tâche :

- `score` : `WorkflowScore` (score_final + diagnostics + métriques)
- `steps` : liste des étapes exécutées (auditable)
- `error` : erreur technique hors-sandbox (rare)

**Architecture du mode orch** (post-#35) :

```
workflow_orch/           (package, 8 modules)
├── bootstrap.py         build_orchestrator (LazyLLM, pas de chargement eager)
├── extraction.py        find_*_in_workspace, _extract_solution
├── workspace.py         _write_initial_files, snapshot, cleanup
├── generator.py         _build_default_tests
├── audit.py             OrchRunContext
├── runner.py            run_workflow_orch (découpée en 4 helpers)
└── constants.py         chemins, timeout, STEP_ORCH
```

---

## Architecture

### Cycle de vie d'un step

```text
executor.execute_step(orch, dispatcher, ctx, step, exec_ctx)
  ↓
1. Validation (step doit être un dict)
2. Normalisation du step_type (step_type.py)
3. Stockage dans ctx (step_type.py)
4. Logging avant dispatch (logging.py)
5. Stockage analysis si step_type == "analysis" (analysis.py)
6. Pré-génération patch si step_type == "review" (pre_generation.py)
7. Dispatch effectif (dispatch.py)
8. Logging après dispatch (logging.py)
  ↓
Résultat du dispatcher
```

### Modules de `executor/step/`

| Module | Responsabilité | LOC |
|---|---|---|
| `executor.py` | Orchestration pure | ~91 |
| `constants.py` | STEP_TYPE_*, PATCH_KEY, WORKSPACE_ROOT_DEFAULT | ~30 |
| `step_type.py` | `_normalize_step_type`, `_store_last_step` | ~30 |
| `logging.py` | `_log_context_before`, `_log_patch_after`, `_deserialize_patch`, `_log_patch_content` | ~130 |
| `analysis.py` | `_handle_analysis_metadata` | ~40 |
| `pre_generation.py` | `_pre_generate_patch`, `_resolve_file_path`, `_generate_patch_from_file` | ~110 |
| `dispatch.py` | `_dispatch_step` | ~40 |

**Avant le refactor v0.6.5** : `executor.py` faisait **464 LOC**, MI 54.99.
**Après** : **91 LOC**, MI > 70.

### Types de steps

| Step type | Tool | Produit `metadata["patch"]` ? |
|---|---|---|
| `list` | `list_files` | Non |
| `read` | `read_file` | Non |
| `write_file` | `write_file` | Non |
| `edit` | `generate_patch_from_instructions` | Oui (via pipeline) |
| `ast_edit` | `ast_edit` | Non |
| `review` | — | Oui (`_pre_generate_patch` + `patch_recovery`) |
| `finish` | — | Non |
| `analysis` | — | Non |

---

## Bugs corrigés

### Session marathon v0.5.8 → v0.6.0 (12 fixes)

| Tag | Commit | Fix |
|---|---|---|
| `v0.5.8-orch-fixes` | `e1f1faa` | build_request : str → BaseLLM |
| `v0.5.9-orch-cleanup` | `1b51458` | Extraction cascade + cleanup snapshot |
| `v0.5.10-ast-edit-validation` | `a9abb80` | Validation replace_body |
| `v0.5.11-executor-ast-edit` | `57267ac` | `==` → `in` dans EDIT_STEP_TYPES |
| `v0.5.12-edit-json-detection` | `6dcd332` | Validation syntaxique + détection JSON |
| `v0.6.0-orch-6-6` | `d913a51` | Extraction fences + prompt planner + support méthodes |

### Session v0.6.1 → v0.6.5 (5 fixes)

| Tag | Commit | Fix |
|---|---|---|
| `v0.6.1-logging-migration` | `d1a526b` | Migration logging → LoggerManager (8 fichiers) + suppression blavl.txt |
| `v0.6.2-patch-lost-fix` | `028dab0` | Fix "patch LOST after dispatch" (faux positif sur list/read/finish) |
| `v0.6.3-patch-lost-fix-before` | `9fdf59b` | Fix "NO patch key" (faux positif avant dispatch) + suppression test obsolète |
| `v0.6.4-external-tests` | `3c7409b` | External test cases (vérité terrain, 40% du score) + fallback 0.3 |
| `v0.6.5-executor-refactor` | `7269192` | Découpage `executor.py` (464 → 91 LOC, 6 modules) |

### Session v0.7.1-phase5-fixes (2026-10-04)

| Tag | Commit | Fix |
|---|---|---|
| `phase5-deadlock` | `16dd5c3` | Deadlock `asyncio.Semaphore` non réentrant |
| `phase5-config` | `16dd5c3` | Config modèles dédiés (debugger, analysis) |
| `phase5-posthandler` | `9a5d0ea` | Double traitement step review (no-op) |
| `phase5-patch` | `9a5d0ea` | `last_patch = None` + normalisation |
| `phase5-pregen` | `9a5d0ea` | `pre_generation` cascade `last_result` |
| `phase5-logs` | `9a5d0ea` | 4 warnings cosmétiques → debug |

### Session v0.8.6 — Dette #35 (2026-10-13)

**Chantier « Xenon B partout + split des fichiers > 500 LOC »** :
**19 blocs C → 0**. Le mode `orch` est concerné par :

- `workflow_orch.py` (736 LOC) → **package `workflow_orch/`** (8 modules)
- `harness.py` (617 LOC) → **package `harness/`** (7 modules)
- `scorer.py` (700 LOC) → **package `scorer/`** (7 modules)
- `sandbox.py` (457 LOC) → **package `sandbox/`** (7 modules)
- `report.py` (746 LOC) → **package `report/`** (6 modules)

**Zéro régression** : 2611 tests passent, pylint 10.00/10, API publique
inchangée grâce aux `__init__.py`.

Voir `docs/BUGS.md` #35 pour le détail complet.

#### Bug critique : deadlock `asyncio.Semaphore`

**Cause** : `handle_review_step` (via `handler.py`) appelait
`run_controlled` alors que le dispatcher avait déjà acquis
`parallel_semaphore`. `asyncio.Semaphore` n'étant pas réentrant,
le second appel bloquait **définitivement**.

**Preuve** :

- py-spy : `MainThread` en `select()`, `asyncio_0` idle
- Aucun `POST /api/chat` côté Ollama après `Running ReviewerAgent`
- Le benchmark était **bloqué** à chaque run avec reviewer

**Fix** : type central `RunControlled = Optional[Callable]` +
garde-fou runtime anti-réentrance dans `base.run_controlled`.

**Leçon** : la docstring de `run_controlled` **documentait déjà**
la règle. Un développeur l'a enfreinte sans s'en rendre compte.
→ **Ajouter un garde-fou runtime** (détection + log ERROR) pour
que le bug ne revienne jamais silencieusement.

#### Bug critique : double traitement step review

**Cause** : le step `review` était traité **deux fois** :

1. `handle_review_step` (dispatcher) → exécute le reviewer,
   stocke `meta["review_result"] = {"approve": True, ...}`
2. `handle_review_result` (post_handler) → relance l'analyse,
   mais reçoit `result=None` et **écrase** le verdict par `None`
   → rejet artificiel → debugger → boucle

**Impact** : 3 itérations du planner (au lieu de 1), boucle infinie
jusqu'à `MAX_ITERATIONS`.

**Fix** : no-op pour step `review` dans `post_handler.handle_post_step`.

#### Bug : `last_patch = ""`

**Cause** : `ExecutionContext.__init__` initialisait `last_patch=""`
(string vide). `analyzer._deserialize_patch` faisait
`json.loads("")` → `JSONDecodeError`.

**Impact** : warnings bruyants à chaque review, patch non exploité.

**Fix** : `last_patch=None` + normalisation `""` → `None` dans
`context_preparer` et `analyzer._deserialize_patch`.

#### Bug : `pre_generation` sans `file_path`

**Cause** : `_resolve_file_path` cherchait en 3 cascades
(`last_step`, `last_write_file`, `patch`), toutes vides pour
`write_file` + review.

**Impact** : warning à chaque review, reviewer auto-approuvé
sans contenu.

**Fix** : 4e cascade `last_result` (JSON).

**Bonus** : le reviewer reçoit maintenant un **vrai patch**
à reviewer (au lieu d'auto-approuver sans contenu).

---

## Décisions techniques

### 1. `PATCH_PRODUCING_STEP_TYPES = {"review"}`

**Contexte** : `_log_context_before` et `_log_patch_after` vérifiaient
`metadata["patch"]` pour **tous** les steps. Or seuls certains steps ont ce
contrat → warnings "patch LOST" / "NO patch key" parasites.

**Décision** : ne vérifier `metadata["patch"]` que pour les steps dont
le **contrat** l'exige :

- `edit` → produit `metadata["patch"]` mais l'absence est gérée par
  `handle_edit_outcome` (retry_loop)
- `ast_edit` → ne touche jamais `ctx.metadata`
- **`review`** → seul step dont le contrat exige `metadata["patch"]`

**Justification** : *"Un warning qui se déclenche dans un cas légitime
est un bug du warning."*

### 2. `external_tests` — 40% du score

**Problème** : les tests par défaut (`assert callable(fibonacci)`) ne
mesurent pas la qualité réelle du code. Un LLM qui écrit
`def fibonacci(n): pass` obtient un score plein.

**Solution** : tests externes fournis par le benchmark, stockés dans
`benchmarks/agentic/tasks/external_tests/<task_id>.py`. Exécutés **en plus**
des tests du LLM (2 runs pytest dans le même sandbox).

**Nouveaux poids** :

| Critère | Avant | Après |
|---|---|---|
| `WEIGHT_SANDBOX` | 0.6 | 0.4 |
| `WEIGHT_EXTERNAL_TESTS` | — | **0.4** |
| `WEIGHT_TESTS_COUNT` | 0.2 | 0.1 |
| `WEIGHT_NAMING` | 0.1 | 0.05 |
| `WEIGHT_TYPES` | 0.1 | 0.05 |

**Fallback pénalisant** : sans `external_tests` configuré, score
plafonné à **0.3** (force la rigueur).

### 3. Découpage `executor.py`

**Avant** : 464 LOC, MI 54.99, 7 responsabilités mélangées.

**Après** : 91 LOC d'orchestration pure + 6 modules dédiés.

**Principes** :

- Une responsabilité = un module
- API publique inchangée (`execute_step` reste importable du même chemin)
- Chaque module testable indépendamment

### 4. `RunControlled = Optional[Callable]` (Phase 5)

**Contexte** : le step `review` peut être exécuté par le dispatcher
qui a **déjà** acquis `parallel_semaphore`. Le sous-appel
`run_reviewer` ne doit donc **pas** réacquérir le sémaphore.

**Décision** : type central `RunControlled` (alias `Optional[Callable]`)
qui documente la sémantique :

- `None` = sémaphore déjà tenu → exécution directe
- `Callable` = sémaphore à acquérir → passage par `orch.run_controlled`

**Garde-fou runtime** : `base.run_controlled` détecte la réentrance
via `_semaphore_owner` (task courante) et log un ERROR au lieu de
deadlocker silencieusement.

### 5. Post-handler no-op pour `review` (Phase 5)

**Contexte** : le step `review` était traité **deux fois** — une fois
par le dispatcher (exécution + verdict), une fois par le post-handler
(réanalyse). Le post-handler écrasait le verdict par `None`
(convention approve → retour `None`).

**Décision** : le post-handler est **no-op** pour le step `review`.
Il est déjà entièrement traité par `handle_review_step`.

**Justification** : un seul traitement, un seul propriétaire du verdict.

### 6. Découpage `workflow_orch.py` (Dette #35)

**Avant** : 736 LOC, 6 responsabilités (bootstrap, extraction,
workspace, tests par défaut, audit, runner).

**Après** : package `workflow_orch/` (8 modules, chacun < 270 LOC).

**Note importante** : le `TASKS_DIR = Path(__file__).parent.parent / "tasks"`
a été conservé tel quel dans `workflow_orch/constants.py` — le
`parent.parent` est correct car `constants.py` est désormais dans
`workflow_orch/`, donc `parent.parent` remonte bien à `benchmarks/agentic/`.

---

## Métriques de la session

### Session v0.6.0 → v0.6.5 (historique)

| Métrique | Avant (v0.6.0) | Après (v0.6.5) |
|---|---|---|
| Tests | 2262 | **2288** |
| pylint | 10.00/10 | 10.00/10 |
| `executor.py` LOC | 464 | **91** |
| Score `algo` | 0.817 | **0.908** |
| Score `api` | 0.817 | **0.908** |
| Score `bug_fix` | 0.850 | **0.925** |
| Score `feature` | 0.850 | **0.925** |
| Score `fibonacci` | 0.817 | **0.908** |
| Score `refactor` | 0.850 | **0.925** |
| Variance (`--runs 3`) | inconnue | **0.0000** |
| Warnings "patch LOST" | ~12/run | **0** |

### Session v0.7.1-phase5-fixes (historique)

| Métrique | Avant | Après |
|---|---|---|
| Tests | 2278 | **2284** |
| pyright | 0 | **0** |
| Bench avec reviewer | ❌ Deadlock | ✅ 15s |
| Itérations planner | 3 | **1** |
| `reviewer_used` | False (bloqué) | **True** |
| `debugger_used` | True (rejet) | **False** |
| Warnings bench | 5+ | **0** |

### Session v0.8.6 — Dette #35 (2026-10-13)

| Métrique | Avant | Après |
|---|---|---|
| Blocs C (xenon) | 19 | **0** |
| Tests | 2611 | 2611 |
| Pylint | 10.00/10 | 10.00/10 |
| Pyright | 0 | 0 |

---

## Commandes utiles

### Lancer le benchmark

Depuis v0.7.0, le CLI unifié `forge` est recommandé :

```bash
# Mode orch, 1 run
forge benchmark --mode orch --runs 1

# Mode orch, 3 runs (variance)
forge benchmark --mode orch --runs 3

# Mode llm (LLM direct, sans orchestrateur)
forge benchmark --mode llm --runs 1

# Tâche spécifique
forge benchmark --mode orch --task fibonacci

# Avec reviewer (Phase 5)
FORGECODE_BENCH_WITH_REVIEW=1 forge benchmark --mode orch --task algo
```

### Compatibilité `python -m`

Les commandes `python -m forgecode.benchmarks.agentic.run` restent
disponibles (compat historique).

### Vérification rapide

```bash
make lint 2>&1 | grep "rated at"     # → 10.00/10
pytest -q 2>&1 | tail -1             # → 2611 passed
make complexity 2>&1 | tail -5       # → silencieux (0 bloc C)
git log --oneline -5                 # → HEAD post-#35
```

### Analyse des runs

```bash
python -c "
import json
from pathlib import Path
latest = sorted(Path('src/forgecode/benchmarks/agentic/runs').glob('*.json'))[-1]
data = json.loads(latest.read_text())
for c in data['cells']:
    print(f\"{c['task_id']:<12} {c['pass_rate']:.2f} {c['score_mean']:.4f}\")
"
```

---

## Leçons apprises

1. **Un warning dans un cas légitime = bug du warning.**
2. **Un test qui passe seul mais échoue en suite = purger `__pycache__`.**
3. **Pre-commit stash les non-stagés → toujours `git add` TOUT.**
4. **Pre-commit modifie des fichiers → re-stager + re-commiter.**
5. **`git log --oneline -1` AVANT de tagger.**
6. **`git add` échoue → ne pas tagger.**
7. **Un test qui valide un effet de bord = test obsolète.**
8. **Un sémaphore asyncio n'est PAS réentrant** → un seul niveau
   d'acquisition (le dispatcher). Les sous-appels reçoivent `None`.
9. **Un step ne doit être traité qu'une fois** → pas de double
   analyse dispatcher + post_handler.
10. **Un split de package ne casse pas les imports** grâce aux
    `__init__.py` qui réexportent l'API publique (#35).
11. **Un `Path(__file__).parent` doit être vérifié après un split**
    (le chemin relatif change).

---

## Références

- `docs/BENCHMARK_AGENTIC.md` — documentation du benchmark
- `docs/BENCH.md` — guide bench multi-modèles
- `docs/BUGS.md` — dette technique restante
- `docs/QUALITY.md` — politique de complexité (0 bloc C)
- `agents/orchestrator/executor/step/` — modules du step
- `benchmarks/agentic/workflow_orch/` — package (post-#35)
- `benchmarks/agentic/tasks/external_tests/` — tests de vérité terrain
