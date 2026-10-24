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

### Bench 5 configs — 13 tâches (v0.8.7, 2026-10-18)

**Run complet** : `make bench-all-configs` (5 configs × 13 tâches = 65 runs, ~20 min).

| Config | Modèle | Moyenne | External | Énergie | Verdict |
|--------|--------|---------|----------|---------|---------|
| `models_7b.json` | qwen2.5-coder:7b | **0.881** | **13/13** | **18.1 Wh** | 🥇 **Recommandé** |
| `models_32b.json` | qwen2.5-coder:32b | 0.881 | 13/13 | 47.0 Wh | 🥈 Égal mais 2.6× énergie |
| `models_14b.json` | qwen2.5-coder:14b | 0.790 | 10/13 | 21.2 Wh | 🥉 Moins bon que 7b |
| `models_qwen3_30b.json` | qwen3-coder:30b | 0.799 | 10/13 | 19.7 Wh | ⚠️ Moins bon que 7b |
| `models_qwen3_27b.json` | qwen3.6:27b | **0.504** | **4/13** | **84.2 Wh** | ❌ **Tool calling cassé** |

**Conclusion** :

- **Le 7b est le meilleur compromis** : score max (0.881), fiabilité max (13/13),
  énergie min (18.1 Wh). **Recommandé** pour le rôle `coding` (D-RANK-5).
- **Le 32b est égal** (0.881, 13/13) mais **2.6× plus énergivore** (47.0 Wh).
  **Pas de gain** par rapport au 7b.
- **Le 14b est moins bon** que le 7b (0.790, 10/13). Échecs sur
  `analysis_explore` (0.845), `async_conversion` (0.460), `debug_complex` (0.083).
- **`qwen3_30b` échoue** sur 3 tâches (`analysis_explore` 0.845, `fibonacci` 0.000,
  `refactor_complex_class` 0.880). Score 0.799, **moins bon que le 7b**.
- **`qwen3_27b` est cassé** (tool calling Ollama) : 0.504, 4/13 échecs,
  **84.2 Wh** (le plus énergivore car il recommence). **Ne pas utiliser.**

**Détail par tâche** (voir `python3 scripts/bench_compare.py --last 65`) :

| Task | 7b | 14b | 32b | qwen3_27b | qwen3_30b |
|------|----|----|-----|-----------|-----------|
| algo | ✅ 0.908 | ✅ 0.908 | ✅ 0.908 | ✅ 0.908 | ✅ 0.908 |
| analysis_explore | ✅ 0.925 | ❌ 0.845 | ✅ 0.925 | · 0.000 | ❌ 0.845 |
| api | ✅ 0.933 | ✅ 0.933 | ✅ 0.933 | ✅ 0.933 | ✅ 0.933 |
| async_conversion | ✅ 0.710 | ❌ 0.460 | ✅ 0.710 | ✅ 0.960 | ✅ 0.710 |
| bug_fix | ✅ 0.925 | ✅ 0.925 | ✅ 0.925 | · 0.000 | ✅ 0.925 |
| debug_complex | ✅ 0.933 | ❌ 0.083 | ✅ 0.933 | · 0.000 | ✅ 0.933 |
| extract_class_with_decorators | ✅ 0.956 | ✅ 0.956 | ✅ 0.956 | ❌ 0.513 | ✅ 0.956 |
| feature | ✅ 0.925 | ✅ 0.925 | ✅ 0.925 | · 0.000 | ✅ 0.925 |
| fibonacci | ✅ 0.908 | ✅ 0.908 | ✅ 0.908 | ✅ 0.908 | · 0.000 |
| fix_subtle_bug | ✅ 0.708 | ✅ 0.708 | ✅ 0.708 | ❌ 0.658 | ✅ 0.708 |
| refactor_algorithmic | ✅ 0.708 | ✅ 0.708 | ✅ 0.708 | ❌ 0.675 | ✅ 0.708 |
| refactor_complex_class | ✅ 0.955 | ✅ 0.955 | ✅ 0.955 | ❌ 0.510 | ❌ 0.880 |
| refactor_split | ✅ 0.956 | ✅ 0.956 | ✅ 0.956 | ❌ 0.488 | ✅ 0.956 |

**`qwen3_27b`** : 9 échecs sur 13 (tool calling cassé via Ollama, parser `qwen3.5` inadapté).
**`qwen3_30b`** : 3 échecs (tool calling intermittent, moins fiable que qwen2.5-coder).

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

### Comparaison Ollama vs llama.cpp (2026-10-18)

**GGUF (6 configs)** :

| Config | Modèle | Moyenne | External | Énergie |
|--------|--------|---------|----------|---------|
| `gguf_qwen7b` | qwen2.5-coder-7b | 0.894 | 12/13 | 31.7 Wh |
| `gguf_qwen7b_plain` | qwen2.5-7b | 0.868 | 12/13 | 40.4 Wh |
| `gguf_llama31` | llama3.1-8b | 0.834 | 11/13 | 28.6 Wh |
| `gguf_mistral7b` | mistral-7b | 0.667 | 6/13 | 34.8 Wh |
| `gguf_deepseek14b` | deepseek-r1-14b | 0.605 | 5/13 | 85.8 Wh |
| `gguf_deepseek7b` | deepseek-r1-7b | 0.575 | 4/13 | 101.2 Wh |

**Comparaison directe (même modèle `qwen2.5-coder:7b`)** :

| Métrique | Ollama | llama.cpp | Gagnant |
|----------|--------|-----------|---------|
| Score | 0.881 | 0.894 | llama.cpp (+1.5%, négligeable) |
| External | **13/13** | 12/13 | **Ollama** |
| Énergie | **18.1 Wh** | 31.7 Wh | **Ollama** (-43%) |

**Verdict** : **Ollama gagne** (fiabilité + énergie).
- llama.cpp recharge le modèle à chaque run (13 rechargements)
- Ollama garde le modèle chaud (`OLLAMA_KEEP_ALIVE=60s`)

**Décision** : **Ollama** pour le `coding` (D-RANK-5). Les GGUF sont documentés comme alternatives.

### Bench modèles alternatifs (2026-10-23)

**3 modèles testés** : `qwen3_coder_next` (80B MoE), `devstral` (24B), `glm47` (30B MoE).

| Modèle | Moyenne | External | Énergie | Verdict |
|--------|---------|----------|---------|---------|
| `qwen3_coder_next` | 0.875 | 12/13 | 31.7 Wh | 🥈 Alternative |
| `glm47` | 0.726 | 9/13 | 33.1 Wh | ❌ Pas fiable |
| `devstral` | 0.703 | 9/13 | 20.7 Wh | ❌ Pas fiable |

**Conclusion** : **aucun ne bat le 7b** (0.881, 13/13, 18.1 Wh).
- `qwen3_coder_next` : score quasi-identique (0.875), mais 12/13 et 2× énergie.
- `glm47` et `devstral` : échecs sur `fibonacci` (0.000) et `refactor_split` (0.463) → tool calling instable.
- **D-RANK-5 confirmé** : `qwen2.5-coder:7b` (Ollama) pour le `coding`.

### Debugger 30b (2026-10-24)

**Test** : `qwen3-coder:30b` comme `debugger` (au lieu de `deepseek-r1:14b`), avec `coding` = `qwen3-coder:30b`.

| Tâche | `qwen3_30b` (baseline) | `qwen3_30b_debugger30b` | Delta |
|-------|------------------------|--------------------------|-------|
| `fibonacci` | 0.000 ❌ | **0.908** ✅ | **+0.908** 🔥 |
| `analysis_explore` | 0.845 ❌ | 0.845 ❌ | = |
| `refactor_complex_class` | 0.880 ❌ | 0.880 ❌ | = |
| **Moyenne** | **0.799** | **0.869** | **+0.070** |

**Verdict** : le debugger 30b **corrige `fibonacci`** (0.000 → 0.908), **mais pas `analysis_explore` ni `refactor_complex_class`**.
- **Score** : 0.869 (11/13) vs 0.799 (10/13) → **+0.070**
- **Énergie** : 20.6 Wh vs 19.7 Wh → **+4.5%**
- **Le 7b reste meilleur** (0.881, 13/13, 18.1 Wh).

### Test debugger 30b (2026-10-24) — invalide

**Test** : `qwen3-coder:30b` comme `debugger` (au lieu de `deepseek-r1:14b`).

**Résultat** : **`debugger_used = 0.00` sur les 13 tâches**. Le debugger n'a **jamais** été invoqué.

**Pourquoi ?** Le `sandbox` réussit (score > 0.8) sur toutes les tâches → le reviewer approuve → **pas besoin de debugger**.

**Conclusion** : **test invalide**. On ne peut pas conclure sur la qualité du debugger 30b.

**Pour tester le debugger**, il faut une tâche où le coding **échoue totalement** (score < 0.5). Avec `qwen3-coder:30b`, aucune tâche n'échoue totalement.

**Décision** : **abandonner** le test du debugger 30b. Le 7b reste le meilleur (D-RANK-5).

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

## Anomalies connues

### Test debugger 30b (2026-10-24) — invalide

**Test** : `qwen3-coder:30b` comme `debugger` (au lieu de `deepseek-r1:14b`).

**Résultat** : **`debugger_used = 0.00` sur les 13 tâches**. Le debugger n'a **jamais** été invoqué.

**Preuve** (run `fibonacci`, `2026-10-24_181026.json`) :
```
orchestrator: code_length=5
coder: code_length=255, sandbox_passed=True   ← Le coding réussit
tester: code_length=82
```

Le `sandbox_passed=True` → le coding a réussi du premier coup → pas de debugger.

**Pourquoi ?** Le `sandbox` réussit (score > 0.8) sur toutes les tâches → le reviewer approuve → **pas besoin de debugger**.

**Conclusion** : **test invalide**. On ne peut pas conclure sur la qualité du debugger 30b.

**Pour tester le debugger**, il faut une tâche où le coding **échoue totalement** (score < 0.5). Avec `qwen3-coder:30b`, aucune tâche n'échoue totalement (sauf `fibonacci` avec la config baseline, mais avec le debugger 30b, `fibonacci` passe à 0.908).

**Décision** : **abandonner** le test du debugger 30b. Le 7b reste le meilleur (D-RANK-5).

### 14b sur `debug_complex` (2026-10-18)

**Symptôme** : `qwen2.5-coder:14b` échoue systématiquement sur `debug_complex`
(0.083, 3/3 runs). Le 7b et le 32b réussissent (0.933).

**Cause** : le 14b est **"trop zélé"**. En optimisant `_check_divisors`, il
**supprime `is_prime`** (qu'il juge inutile). Le pipeline `write_file` du bench
**remplace tout `solution.py`** par le code généré, donc `is_prime` est perdu.
Le test externe échoue (`ImportError: is_prime`).

**Pourquoi 7b et 32b réussissent** : ils **gardent `is_prime`** et modifient
seulement `_check_divisors`.

**Ce n'est PAS un bug de ForgeCode** :

- Le bench utilise `write_file` (remplace tout `solution.py`)
- En production, ForgeCode utilise `edit` ciblé (modifie une partie)

**Ce n'est PAS un bug du prompt** :

- Le prompt dit explicitement `⚠️ CRITICAL — NE PAS SUPPRIMER is_prime`
- Le 14b l'ignore quand même
- Testé avec `max_tokens: 2048` et `import math` dans `initial_code` : pas de changement

**Décision** :

- **Documenté** (cette section)
- **Pas de fix** : c'est un comportement du modèle, pas du pipeline
- **Le 14b reste bon sur 10/13 tâches** (0.790)
- **En production** : utiliser `qwen2.5-coder:7b` pour `coding` (D-RANK-5)

---

## Voir aussi

- `docs/BENCHMARK.md` — benchmark simple (vitesse)
- `docs/DIAGNOSTIC_ORCH.md` — architecture du mode orch + bugs corrigés
- `docs/QUALITY.md` — quality gate (pylint, xenon, auto_refactor)
- `docs/BUGS.md` — dette technique restante
- `docs/CONFIG.md` — configuration (ranking.json, OLLAMA_ENV, 5 configs)
- `prompts/autonomous/*.md` — prompts de production (≠ prompts du benchmark)
