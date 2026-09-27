# Diagnostic Orchestrateur — Phase 3

Documentation des bugs corrigés, de l'architecture et des décisions
techniques pour le mode `orch` (AgentOrchestrator) du benchmark agentique.

**Dernière mise à jour** : 27 septembre 2026 (v0.6.5-executor-refactor).

---

## Vue d'ensemble

Le mode `orch` teste le **système ForgeCode complet** :

- `AgentOrchestrator` + agents de prod
- prompts de prod (`prompts/autonomous/*.md`)
- config `models.json` (1 LLM par rôle)
- écriture dans `workspace/`

**État actuel** :

- **2288 tests** (pytest)
- **pylint 10.00/10**
- **6/6 tâches passent** en mode orch
- **scores 0.908-0.925** (avec critère `external_tests`)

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

---

## Métriques de la session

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

---

## Commandes utiles

### Lancer le benchmark

```bash
# Mode orch, 1 run
python -m benchmarks.agentic.run --mode orch --runs 1

# Mode orch, 3 runs (variance)
python -m benchmarks.agentic.run --mode orch --runs 3

# Mode llm (LLM direct, sans orchestrateur)
python -m benchmarks.agentic.run --mode llm --runs 1

# Tâche spécifique
python -m benchmarks.agentic.run --mode orch --task fibonacci
```

### Vérification rapide

```bash
make lint 2>&1 | grep "rated at"     # → 10.00/10
pytest -q 2>&1 | tail -1             # → 2288 passed
make complexity 2>&1 | tail -5       # → silencieux
git log --oneline -5                 # → HEAD v0.6.5
```

### Analyse des runs

```bash
python -c "
import json
from pathlib import Path
latest = sorted(Path('benchmarks/agentic/runs').glob('*.json'))[-1]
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

---

## Références

- `doc/BENCHMARK_AGENTIC.md` — documentation du benchmark
- `doc/BUGS.md` — dette technique restante
- `agents/orchestrator/executor/step/` — modules du step
- `benchmarks/agentic/tasks/external_tests/` — tests de vérité terrain
