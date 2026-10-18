# Benchmark agentique ForgeCode

Documentation du benchmark agentique (workflow multi-agents, modes `llm`
et `orch`).

---

## Vue d'ensemble

ForgeCode dispose de **3 benchmarks** complémentaires :

| Benchmark | Mesure | Compare |
|---|---|---|
| `benchmarks/simple/` | Vitesse + qualité brute d'un modèle | Backends (Ollama vs llama.cpp) |
| `benchmarks/agentic/` | Performance du **système complet** | Specs × tâches |
| `benchmarks/ranking/` | Classement pondéré | Specs sur profils |

Ce document couvre le **benchmark agentique** (workflow multi-agents,
modes `llm` et `orch`) et son **classement** (ranking).

---

## Architecture

```
benchmarks/agentic/
├── protocols.py         Protocole LLMProtocol (typage structurel)
├── roles.py             5 rôles : planner, coder, tester, debugger, reviewer
├── sandbox/             Exécution isolée du code généré (package)
│   ├── core.py            run_code_sync / run_code
│   ├── pytest_runner.py   2 runs pytest (LLM + externe) + parsing ratio
│   └── ...
├── scorer/              Score multi-critères + diagnostics (package)
│   ├── criteria.py        critères (_score_*, _compute_score_final)
│   ├── diagnostics.py     errors, false positives, reviewer, agents
│   └── workflow.py        score_workflow
├── workflow_llm.py      Orchestration du workflow (LLM direct)
├── workflow_orch/       Orchestration via AgentOrchestrator (package)
│   ├── bootstrap.py       build_orchestrator
│   ├── extraction.py      find_*_in_workspace
│   ├── runner.py          run_workflow_orch
│   ├── sandbox_helpers.py  run_sandbox_with_debugger
│   ├── scoring_helpers.py  score_and_finalize, finalize_with_quality
│   └── ...
├── spec.py              Spécifications déclaratives des LLMs (mode llm)
├── orch_spec.py         Spécifications pour le mode orch
├── specs.json           4 specs fournies par défaut
├── harness/             Orchestration multi-specs × multi-tâches (package)
│   ├── summary.py         CellSummaryAgentic
│   ├── orchestration.py   run_benchmark_agentic / orch
│   └── ...
├── report/              Rapport markdown + alertes (package)
│   ├── alerts.py          Alert + compute_alerts (11 signaux)
│   ├── aggregation.py     aggregate_by_spec / by_task
│   ├── markdown.py        render_markdown
│   └── persistence.py     save_report
├── run/                 CLI (--mode llm|orch) (package)
├── workspace.py         Backup/restore du workspace (mode orch)
├── power_monitor.py     Mesure énergie (NVML GPU + TDP CPU)
└── tasks/               13 tâches JSON + external_tests/
```

### Workflow exécuté (mode `llm`)

```
planner → coder → tester → sandbox
                              ↓
                         (si échec)
                              ↓
                    tester_fix → sandbox  (max 1×)
                              ↓
                    debugger → sandbox    (boucle max 3×)
                              ↓
                         reviewer
                              ↓
                          scorer
```

### Workflow exécuté (mode `orch`)

```
AgentOrchestrator.handle_with_meta(prompt)
    ↓
planner (interne) → plan de steps
    ↓
executor.execute_step() pour chaque step
    ↓
[list, read, edit, ast_edit, review, finish...]
    ↓
extraction du code produit (cascade stricte)
    ↓
sandbox (2 runs pytest : tests LLM + external_tests)
    ↓
scorer
```

---

## Modes d'exécution

### Mode `llm`

Appelle les LLMs **directement** via `roles.py` (prompts simplifiés du
benchmark). Mesure la performance **brute** du modèle sur le workflow
multi-agents.

```bash
forge benchmark --mode llm --runs 1
```

### Mode `llm-prod`

Variante du mode `llm` qui utilise les **prompts de production**
(`prompts/autonomous/*.md`). Sert à la triangulation : vérifier si les
prompts prod sont autonomes (ils ne le sont pas — voir #8).

```bash
forge benchmark --mode llm-prod --runs 1
```

### Mode `orch`

Utilise le **système ForgeCode complet** (`AgentOrchestrator` + agents
de prod + prompts de prod + `config/models.json`). Mesure la performance
**du système**, pas juste du modèle.

```bash
forge benchmark --mode orch --runs 1
```

**Différences clés** :

| Aspect | Mode `llm` | Mode `orch` |
|---|---|---|
| Appel LLM | Direct (roles.py) | Via AgentOrchestrator |
| Prompts | Simplifiés (benchmark) | Production (`prompts/autonomous/*.md`) |
| Modèles | 1 par spec | 1 par rôle (`config/models.json`) |
| Workspace | Tmpdir isolé | `workspace/` (backup/restore) |
| Extraction code | Directe | Cascade stricte (`find_solution_in_workspace`) |

---

### Mode `orch` avec reviewer (Phase 5)

Par défaut, le reviewer est **désactivé** en mode benchmark
pour éviter les appels LLM supplémentaires.

Pour l'activer et tester le chemin reviewer :

```bash
FORGECODE_BENCH_WITH_REVIEW=1 forge benchmark --mode orch --task algo
```

**Résultat attendu** :

```
🧪 [BENCH] task=algo agents_used={
    'architect_used': False,
    'analysis_used': False,
    'debugger_used': False,
    'reviewer_used': True
}
```

**Notes** :

- Depuis v0.7.1-phase5-fixes, le reviewer ne deadlock plus
  (fix `asyncio.Semaphore` non réentrant).
- Le reviewer reçoit un **vrai patch** à reviewer (au lieu
  d'auto-approuver sans contenu).

**Désactiver** (défaut) :

```bash
forge benchmark --mode orch --task algo
# → FORGECODE_DISABLE_AUTO_REVIEW=1 est posé automatiquement
```

---

## Installation

Aucune. Le benchmark utilise le venv existant.

**Pré-requis** :

- Ollama en écoute sur `http://localhost:11434`
- (Optionnel) llama.cpp avec CUDA pour les specs GPU

**Vérifications rapides** :

```bash
curl -s http://localhost:11434/api/tags | \
  python -c "import sys, json; print('Models:', len(json.load(sys.stdin)['models']))"

python -c "from llama_cpp import llama_cpp; print('CUDA:', llama_cpp.llama_supports_gpu_offload())"
```

---

## Configuration des modèles

Le bench agentique utilise **5 configs** (`config/models_*.json`), chacune
définissant un modèle par rôle (planner, coding, reasoning, debugger,
analysis, reviewer, fallback) :

| Config | Modèle principal | Taille | Rôle |
|--------|------------------|--------|------|
| `models_7b.json` | `qwen2.5-coder:7b-instruct` | 4.7 GB | Référence rapide |
| `models_14b.json` | `qwen2.5-coder:14b-instruct-q4_K_M` | 9 GB | Équilibre |
| `models_32b.json` | `qwen2.5-coder:32b-instruct-q4_K_M` | 19 GB | Qualité max (lent) |
| `models_qwen3_27b.json` | `qwen3.6:27b-q4_K_M` | 17 GB | Planner/coding |
| `models_qwen3_30b.json` | `qwen3-coder:30b` (MoE) | 18 GB | Coding spécialisé |

### ⚠️ Pièges connus

- **`qwen3.6:27b`** : **tool calling cassé via Ollama**.
  Le modèle répond mais n'émet pas de tool calls valides (le template
  Ollama parse `qwen3.6` avec le parser `qwen3.5`, ce qui avale les
  tool calls). Résultat : `solution.py` reste inchangé, score ~0.03
  sur `fibonacci` (vs 0.908 pour 7B). **Ne pas utiliser** pour le
  workflow agentique tant que ce n'est pas corrigé côté Ollama.
- **`qwen3-coder:30b`** : **OK**. Spécialisé code (MoE), tool calling
  fiable. Score à mesurer sur les 13 tâches.
- **`qwen2.5-coder:*`** : **fiables**. Référence pour le bench.

### `OLLAMA_ENV` — critique

Toutes les cibles `make bench-*` utilisent :

    OLLAMA_ENV := \
        OLLAMA_MAX_LOADED_MODELS=1 \
        OLLAMA_NUM_PARALLEL=1 \
        OLLAMA_KEEP_ALIVE=60s

**Pourquoi** :
- `OLLAMA_MAX_LOADED_MODELS=1` : un seul modèle en VRAM à la fois
  → **évite les OOM** quand on enchaîne 5 configs.
- `OLLAMA_NUM_PARALLEL=1` : une seule requête parallèle
  → **comportement déterministe**.
- `OLLAMA_KEEP_ALIVE=60s` : décharge le modèle après 60s d'inactivité
  → **libère la VRAM** entre les tâches.

**Sans `OLLAMA_ENV`**, Ollama peut charger 2 modèles en parallèle
pendant `bench-all-configs`, ce qui provoque un OOM sur les GPU
< 24 GB.

### Configurations multi-modèles

**Fichiers** :

- `config/models.json` — config par défaut (14b)
- `config/models_7b.json` — Qwen 2.5 Coder 7b
- `config/models_14b.json` — Qwen 2.5 Coder 14b
- `config/models_32b.json` — Qwen 2.5 Coder 32b
- `config/models_qwen3_27b.json` — Qwen 3.6 27b
- `config/models_qwen3_30b.json` — Qwen 3 Coder 30b

**Créer une config alternative** :

```bash
cp config/models.json config/models_custom.json
# Éditer le bloc "coding_*"
```

**Important** : garder `"role": "coding"` pour le routage.

---

## Utilisation

### CLI unifié `forge`

Depuis v0.7.0, le CLI unifié `forge` est le point d'entrée recommandé :

```bash
forge benchmark --list-specs
forge benchmark --list-tasks
```

### Compatibilité `python -m`

Les commandes `python -m forgecode.benchmarks.agentic.run` restent
disponibles (compat historique) :

```bash
python -m forgecode.benchmarks.agentic.run --list-specs
python -m forgecode.benchmarks.agentic.run --list-tasks
```

### Run minimal (validation)

```bash
forge benchmark --mode orch --task fibonacci --runs 1
```

### Run complet

```bash
# Mode llm (LLM direct)
forge benchmark --mode llm --runs 1

# Mode orch (système complet)
forge benchmark --mode orch --runs 1

# Avec variance (3 runs par cellule)
forge benchmark --mode orch --runs 3
```

### Options utiles

| Option | Effet |
|---|---|
| `--mode {llm,llm-prod,orch}` | Mode d'exécution |
| `--spec SPEC_ID` | Cibler une spec |
| `--task TASK_ID` | Cibler une tâche |
| `--runs N` | N runs mesurés par cellule |
| `--warmup N` | N warmups jetés |
| `--max-debug N` | Itérations debugger max (mode llm) |
| `--timeout S` | Timeout sandbox par exécution |
| `--no-save` | Ne pas écrire de rapport |
| `-q` | Mode silencieux |

---

## Commandes Makefile

Depuis v0.8.6, le `Makefile` est splitté en `make/*.mk`
(`variables`, `docker`, `quality`, `tests`, `bench`, `context-rank`,
`clean`). Toutes les cibles `bench-*` utilisent `$(OLLAMA_ENV)`.

### Bench mono-config

    make bench-7b          # 13 tâches sur models_7b.json
    make bench-14b         # 13 tâches sur models_14b.json
    make bench-32b         # 13 tâches sur models_32b.json (lent, ~10h)
    make bench-qwen3-27b   # 13 tâches sur models_qwen3_27b.json
    make bench-qwen3-30b   # 13 tâches sur models_qwen3_30b.json

### Bench complet

    make bench-all          # 3 configs (7b, 14b, 32b) — ~16h
    make bench-all-configs  # 5 configs (7b, 14b, 32b, qwen3_27b, qwen3_30b) — ~26h

### Bench mono-tâche

    make bench-task TASK=fibonacci MODEL=7b
    make bench-task TASK=refactor_split MODEL=qwen3_30b

### Diagnostic et rapports

    make bench-list        # liste les tâches disponibles
    make bench-verify      # vérifie que les tests externes existent
    make bench-summary     # résumé des 13 derniers runs
    make bench-report      # comparaison complète (tous les runs)
    make bench-clean       # nettoie les runs

### Lancer en arrière-plan

    nohup make bench-all-configs > /tmp/bench-all.log 2>&1 &
    echo "PID: $!"

    tail -f /tmp/bench-all.log

---

## Scoring multi-critères

Le score final est une **moyenne pondérée** de 5 ou 6 critères (∈ [0, 1]).

### Sans dimension qualité (défaut historique)

| Critère | Poids | Sens |
|---|---|---|
| `WEIGHT_SANDBOX` | **0.40** | Les tests du LLM passent |
| `WEIGHT_EXTERNAL_TESTS` | **0.40** | Les tests externes passent (vérité terrain) |
| `WEIGHT_TESTS_COUNT` | 0.10 | Nombre de tests ≥ `min_tests` |
| `WEIGHT_NAMING` | 0.05 | Le nom (`function_name` / `class_name`) est respecté |
| `WEIGHT_TYPES` | 0.05 | Présence de type hints ou docstring |

**Total** : 1.0.

### Avec dimension qualité (opt-in)

Activé si la tâche déclare `expected.quality` **et** qu'une
`QualityMetrics` est fournie par le harness (voir Phase B).

| Critère | Poids |
|---|---|
| `WEIGHT_SANDBOX_Q` | 0.30 |
| `WEIGHT_EXTERNAL_TESTS_Q` | 0.30 |
| `WEIGHT_QUALITY` | **0.25** (pylint + xenon) |
| `WEIGHT_TESTS_COUNT_Q` | 0.05 |
| `WEIGHT_NAMING_Q` | 0.05 |
| `WEIGHT_TYPES_Q` | 0.05 |

**Total** : 1.0.

**Score qualité [0, 1]** :

- 1.0 : `pylint_after >= 10.0` ET `xenon_after <= B`
- 0.5 : un seul des deux critères satisfait
- 0.0 : aucun (ou données manquantes)

**Fallback pénalisant** : si `expected.external_tests` est absent, le
score est **plafonné à 0.30** (`FALLBACK_NO_EXTERNAL_TESTS_MAX`).

### Tests externes (vérité terrain)

Les tests par défaut (`assert callable(fibonacci)`) ne mesurent pas la
qualité réelle du code. Un LLM qui écrit `def fibonacci(n): pass` obtient
un score plein.

Pour combler cette faille, chaque tâche peut fournir des **tests
externes** dans `benchmarks/agentic/tasks/external_tests/<task_id>.py` :

```python
# benchmarks/agentic/tasks/external_tests/fibonacci.py
from solution import fibonacci


def test_fibonacci_0():
    assert fibonacci(0) == 0


def test_fibonacci_10():
    assert fibonacci(10) == 55
```

**Mécanique** :

1. Le sandbox écrit `solution.py` + `test_solution.py` (tests du LLM).
2. Si `external_tests` est présent, il écrit aussi `test_external.py`.
3. Il lance **2 runs pytest** : un sur les tests du LLM, un sur les
   tests externes.
4. Le `SandboxResult` porte `passed` (LLM), `external_passed` (booléen)
   et `external_score` (ratio granulaire [0, 1]).

**Score granulaire** (v0.8.3) : `external_score` est le ratio
`passed / (passed + failed + errors)` extrait de la sortie pytest.
Évite l'effet « tout ou rien » (`17 passed, 7 failed` → 0.708 au lieu de 0).

**Nommage** : le dossier `external_tests/` contient un `conftest.py`
avec `collect_ignore_glob = ["*.py"]` pour éviter que pytest ne les
collecte directement (ils dépendent de `solution.py` qui n'existe pas
dans le repo).

---

## Ajouter une spec

Éditer `benchmarks/agentic/specs.json` (mode llm) ou la config
`config/models.json` (mode orch).

```json
{
  "spec_id": "qwen2.5-coder-7b-ollama",
  "canonical_id": "qwen2.5-coder-7b-q4km",
  "backend": "ollama",
  "model_id": "qwen2.5-coder:7b",
  "device": "auto",
  "temperature": 0.0,
  "max_tokens": 1024
}
```

**Champs** :

| Champ | Description |
|---|---|
| `spec_id` | Identifiant unique (apparaît dans le rapport) |
| `canonical_id` | Identité sémantique (modèle + quantization) — **obligatoire** depuis v0.7.2 |
| `backend` | `"ollama"` ou `"llama_cpp"` |
| `model_id` | Nom du modèle côté backend |
| `model_path` | GGUF (requis pour `llama_cpp`) |
| `device` | `"cpu"`, `"gpu"`, `"auto"` (déclaratif) |
| `n_gpu_layers` | Override explicite (llama_cpp) |
| `temperature` | Température de génération |
| `max_tokens` | Tokens max par appel |

**Note** : `canonical_id` est utilisé pour la **jointure cross-benchmark**
(agentic ↔ simple) sur `(canonical_id, backend, device)`.

---

## Ajouter une tâche

Créer `benchmarks/agentic/tasks/<id>.json` :

```json
{
  "id": "my_task",
  "description": "Description pour le planner.",
  "initial_code": "",
  "expected": {
    "function_name": "my_func",
    "external_tests": "external_tests/my_task.py",
    "min_tests": 2
  },
  "config": {
    "temperature": 0.0,
    "max_tokens": 1024
  }
}
```

**Champs `expected`** (utilisés par le scorer) :

| Champ | Utilisé pour |
|---|---|
| `function_name` | Vérifier `def <name>(` dans le code |
| `class_name` | Vérifier `class <name>` (pour refactor POO) |
| `method_name` | Vérifier une méthode dans une classe |
| `external_tests` | Chemin vers les tests externes (vérité terrain) |
| `min_tests` | Nombre minimum de tests attendus |
| `quality` | (Optionnel) Active la dimension qualité (pylint + xenon) |

**`initial_code`** : si non vide, le planner et le coder reçoivent
le code existant pour le corriger/refactorer.

**Créer les tests externes** : ajouter un fichier
`benchmarks/agentic/tasks/external_tests/<id>.py` avec les assertions
de vérité terrain.

---

## Interpréter le rapport

Le rapport est écrit dans `benchmarks/agentic/report.md` (écrasé à
chaque run). Les archives sont dans `benchmarks/agentic/runs/`.

### Sections

1. **🚨 Alertes** : 11 signaux avec action associée
2. **📊 Résumé par spec** : vue d'ensemble (navigation)
3. **📋 Détail par tâche** : tableau par tâche (décision)
4. **🔍 Détails techniques** : config des specs

### Alertes

| Alerte | Seuil | Action si dépassé |
|---|---|---|
| Markdown strippé | > 20 % | Revoir le prompt coder |
| Désaccord reviewer/sandbox | > 15 % | Désactiver ou revoir le reviewer |
| Reviewer faux positifs | > 15 % | Revoir le prompt reviewer |
| Reviewer faux négatifs | > 15 % | Revoir le prompt reviewer |
| False positives debugger | > 10 % | Vérifier l'early stop |
| Debugger utilisé | > 50 % | Améliorer le coder |
| Timeout sandbox | > 5 % | Code LLM boucle |
| Erreurs non corrigées | > 30 % | Debugger inefficace |
| Score faible (< 0.5) | absolu | Tâche mal spécifiée |
| **Régression qualité** | > 0 | pylint baisse (dimension opt-in) |
| **Complexité introduite** | > 0 | nouveau bloc > B (dimension opt-in) |

### Métriques clés

| Métrique | Sens |
|---|---|
| `pass_rate` | Fraction de runs réussis |
| `score_mean` | Score multi-critères moyen (0-1) |
| `score_stdev` | Écart-type du score (variance) |
| `turns_mean` | Itérations moyennes du workflow |
| `errors_fixed_mean` | Erreurs corrigées par run |
| `reviewer_ok_rate` | Taux de verdict "ok" du reviewer |
| `total_power_mean_wh` | Énergie moyenne consommée (Wh) |
| `pylint_delta_mean` | Delta pylint moyen (dimension opt-in) |

### Variance

Avec `--runs N` (N > 1), le rapport affiche `score_stdev`. Une valeur
proche de 0 indique un système **déterministe** sur les tâches testées.

---

## Résultats de référence

### Bench en cours — 5 configs (v0.8.7, 2026-10-18)

Run en cours : `make bench-all-configs` (5 configs × 13 tâches = 65 runs,
~26h). Les résultats seront consolidés dans le récap une fois terminé.

| Config | Modèle | Score attendu | Statut |
|--------|--------|---------------|--------|
| `models_7b.json` | qwen2.5-coder:7b | ~0.881 | ✅ mesuré (13/13) |
| `models_14b.json` | qwen2.5-coder:14b | ~0.728 | ✅ mesuré |
| `models_32b.json` | qwen2.5-coder:32b | ~0.800 | ✅ mesuré |
| `models_qwen3_27b.json` | qwen3.6:27b | ~0.03 | ⚠️ échec attendu (tool calling) |
| `models_qwen3_30b.json` | qwen3-coder:30b | ? | 🚀 en cours |

**Note** : `qwen3.6:27b` échoue sur `fibonacci` (score 0.033), ce qui
confirme que le tool calling via Ollama n'est pas fiable pour ce modèle.
`qwen3-coder:30b` passe `fibonacci` sans alerte (à confirmer sur les
13 tâches).

### Bench 7b — 13 tâches (v0.8.5, 2026-10-11)

| Modèle | Score moyen | External pass | Énergie |
|---|---|---|---|
| `qwen2.5-coder:7b-instruct` | **0.893** | 12/13 | **16.8 Wh** |
| `qwen2.5-coder:14b-instruct-q4_K_M` | 0.761 | 5/8 | 14.5 Wh |
| `qwen2.5-coder:32b-instruct-q4_K_M` | 0.893 | 12/13 | 48.3 Wh |

**Conclusion** : le **7b** offre le même score que le 32b pour
**3× moins d'énergie** et **5× plus rapide**. Recommandé.

**Tâches cassées** :

- `async_conversion` : échoue sur les 3 modèles (limite LLM sur `async`)
- `debug_complex` : seul le 14b échoue (0.083)

### Mode `orch` (v0.6.6, historique)

| Tâche | `pass_rate` | `score_mean` | `score_stdev` |
|---|---|---|---|
| algo | 1.00 | 0.908 | 0.0000 |
| api | 1.00 | 0.908 | 0.0000 |
| bug_fix | 1.00 | 0.925 | 0.0000 |
| feature | 1.00 | 0.925 | 0.0000 |
| fibonacci | 1.00 | 0.908 | 0.0000 |
| refactor | 1.00 | 0.925 | 0.0000 |

---

## Mesure de consommation énergétique

### Principe

- **GPU** : via NVML (`nvidia-ml-py`) — mesure en Joules (exacte)
- **CPU** : estimation TDP × temps × facteur de charge (0.7)
- **Mesure englobante** : tout le workflow (LLM + sandbox)

### Limites

- NVML mesure le GPU TOTAL (toutes apps confondues)
- Le CPU est **estimé** (TDP × 0.7)
- Les valeurs ne sont **pas comparables** entre machines

### Résultats 7b

| Tâche | Énergie | Temps |
|---|---|---|
| `refactor_split` | 2.58 Wh | 42s |
| `refactor_complex_class` | 2.18 Wh | 35s |
| `analysis_explore` | 2.76 Wh | 48s |
| `api` | 1.06 Wh | 19s |
| `fibonacci` | 1.07 Wh | 20s |
| ... | ... | ... |
| **TOTAL** | **16.8 Wh** | ~5 min |

**Énergie moyenne par tâche** : ~1.3 Wh.

### Recommandation matérielle

| Modèle | Taille | CPU/GPU | Temps/run | Verdict |
|---|---|---|---|---|
| **qwen2.5-coder:7b-instruct** | 4.7 GB | **100% GPU** | ~1 min | 🥇 **Recommandé** |
| qwen2.5-coder:14b-instruct-q4_K_M | 9.0 GB | 100% GPU | ~2 min | 🥈 Alternative |
| qwen2.5-coder:32b-instruct-q4_K_M | 21 GB | **50/50 CPU/GPU** | ~5 min | 🚫 Non viable |

**Config recommandée** : `qwen2.5-coder:7b-instruct` pour le rôle `coding`.

---

## Classement pondéré

Après un ou plusieurs runs, lancer le classement :

```bash
# Classement par défaut (quality)
forge rank

# Classement par vitesse
forge rank --profile speed

# Lister les profils
forge rank --list-profiles
```

**Profils disponibles** :

| Profil | Priorité |
|---|---|
| `quality` | Qualité maximale |
| `speed` | Vitesse maximale |
| `economy` | Coût minimal |
| `balanced` | Équilibré |

**Formule** : `composite = Σ (poids_i × normalisé_i)` avec min-max
sur l'ensemble des specs.

**Jointure cross-benchmark** : les cellules sont jointes sur
`(canonical_id, backend, device)` (v0.7.2+).

**Le rapport** est dans `benchmarks/ranking/report.md`.

---

## Sandbox

L'exécution du code généré se fait dans un **sous-processus isolé** :

- **Pas d'`exec()`** : `subprocess.run()` avec timeout SIGKILL
- **Rlimits OS** : CPU (15 s), AS (2 GB), FSIZE (64 MB)
- **Imports stdlib autorisés** (pas d'interdiction au niveau langage)
- **Tmpdir auto-cleanup** (`TemporaryDirectory`)
- **Strip markdown défensif** (mais comptabilisé)
- **2 runs pytest** : tests LLM + tests externes (si fournis)
- **Mesure d'énergie** : NVML GPU + estimation TDP CPU

Voir le package `sandbox/` pour les détails (découpé en modules
`core`, `pytest_runner`, `markdown`, `environ`, `result`).

### Fichiers liés (packages depuis #35)

| Élément | Type | Rôle |
|---|---|---|
| `harness/` | package | Orchestration du bench (7 modules) |
| `scorer/` | package | Calcul du score (7 modules) |
| `sandbox/` | package | Exécution isolée pytest (7 modules) |
| `workflow_orch/` | package | Pipeline AgentOrchestrator (10 modules) |
| `report/` | package | Rendu markdown + alertes (6 modules) |
| `run/` | package | CLI (8 modules) |
| `workflow_llm.py` | module | Workflow LLM direct (découpé en place) |
| `power_monitor.py` | module | Mesure énergie (NVML + TDP) |
| `tasks/*.json` | data | Définition des tâches (13) |
| `tasks/external_tests/*.py` | data | Vérité terrain |
| `scripts/bench_compare.py` | script | Comparaison des runs |

---

## Structure des sorties

```
benchmarks/agentic/
├── report.md                       Rapport du dernier run
└── runs/
    ├── 2026-10-13_143000.json      Archive horodatée
    ├── 2026-10-11_173518.json      Run de référence
    └── current.json                Symlink vers le dernier

benchmarks/ranking/
├── report.md                       Rapport du dernier classement
└── runs/
    ├── 2026-10-13_150000.json
    └── current.json
```

**Format JSON** (v0.7.2+) : `{"metadata": {...}, "cells": [...]}`
avec `canonical_id` sur chaque cellule.

Les fichiers `runs/*.json` sont **gitignored**. Seul `runs/.gitkeep` est suivi.

---

## Bugs résolus

### #31 — Imports croisés manquants (2026-10-10)

**Symptôme** : tous les modèles scoraient 0.513.

**Cause** : le prompt `refactor_split.json` omettait `from models import User`.

**Fix** : ajouter l'import dans les instructions.

**Résultat** : 0.513 → **0.913** (+0.40).

### #31-bis — Scorer binaire (2026-10-10)

**Fix** : `external_score` granulaire (ratio passed/total).

### #32 — `StepsCleanup` inverse source/target (2026-10-10)

**Symptôme** : les 3 `extract_to_file` échouaient sur `refactor_complex_class`.

**Fix** : ajouter `SOURCE FILE: shapes.py` dans les instructions.

### #33 — Mesure de puissance n'englobait pas le LLM (2026-10-11)

**Symptôme** : `measure_power` retournait 0.3s au lieu de 20s.

**Cause** : `score_workflow` était appelé **avant** que `power_total.total_wh`
ne soit calculé (le `@contextmanager` finalise à la sortie du `with`).

**Fix** : déplacer `score.total_power_wh = power_total.total_wh` **après** le `with`.

**Résultat** : mesure correcte (1.08 Wh / 20s au lieu de 0.01 Wh / 0.3s).

---

## Dépannage

### « Aucune spec dans le fichier »

Vérifie que `benchmarks/agentic/specs.json` existe et contient
au moins une spec. Utilise `forge benchmark --list-specs`.

### « Failed to load spec »

- **Ollama** : le modèle n'est pas pull → `ollama pull llama3.1:8b`
- **llama.cpp** : le chemin GGUF est faux → vérifier `model_path`

### « External tests not found »

Vérifier que `benchmarks/agentic/tasks/external_tests/<task_id>.py`
existe. Sinon, le score sera plafonné à 0.30.

### « Aucune donnée à classer »

Aucun run n'a été fait, ou `benchmarks/agentic/runs/current.json`
est absent. Lance un benchmark d'abord.

### Le rapport contient des alertes

C'est **normal** au début. Chaque alerte a une action associée.
Traite-les une par une.

---

## Prochaines étapes

- **Bench complet 5 configs** (7b, 14b, 32b, qwen3_27b, qwen3_30b) — en cours (~26h)
- **Comparaison énergétique** : 7b vs 14b vs 32b (déjà initiée)
- **Documenter** la discrimination entre les modèles
- **Dette #34** : `async_conversion` échoue sur le 7b (limite du modèle)
- **Mini-bench de validation** post-#35 (voir dette ouverte)

---

## Voir aussi

- `docs/BENCHMARK.md` — benchmark simple (vitesse, Ollama vs llama.cpp, historique v0.4.x)
- `docs/CONTEXT.md` — Context Engine (ranking, SBERT, cache)
- `docs/DIAGNOSTIC_ORCH.md` — architecture du mode orch + bugs corrigés
- `docs/QUALITY.md` — quality gate (pylint, xenon, auto_refactor)
- `docs/BUGS.md` — dette technique restante
- `docs/CONFIG.md` — configuration (ranking.json, OLLAMA_ENV, 5 configs)
- `prompts/autonomous/*.md` — prompts de production (≠ prompts du benchmark)
