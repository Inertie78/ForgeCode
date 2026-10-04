# Benchmark agentique ForgeCode

Documentation du benchmark agentique (Phases 1 & 2 de la Phase 3).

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
├── sandbox.py           Exécution isolée du code généré (1 ou 2 runs pytest)
├── scorer.py            Score multi-critères + diagnostics par étape
├── workflow_llm.py      Orchestration du workflow (LLM direct)
├── workflow_orch.py     Orchestration via AgentOrchestrator (mode prod)
├── spec.py              Spécifications déclaratives des LLMs (mode llm)
├── orch_spec.py         Spécifications pour le mode orch
├── specs.json           4 specs fournies par défaut
├── harness.py           Orchestration multi-specs × multi-tâches
├── report.py            Rapport markdown + alertes
├── run.py               CLI (--mode llm|orch)
├── workspace.py         Backup/restore du workspace (mode orch)
└── tasks/               6 tâches JSON + external_tests/
```

### Workflow exécuté (mode `llm`)

```
planner → coder → tester → sandbox
                              ↓
                         (si échec)
                              ↓
                    debugger → sandbox  (boucle max 3×)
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
python -m benchmarks.agentic.run --mode llm --runs 1
```

### Mode `orch`

Utilise le **système ForgeCode complet** (`AgentOrchestrator` + agents
de prod + prompts de prod + `config/models.json`). Mesure la performance
**du système**, pas juste du modèle.

```bash
python -m benchmarks.agentic.run --mode orch --runs 1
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

## Utilisation

### Lister les specs / tâches

```bash
python -m benchmarks.agentic.run --list-specs
python -m benchmarks.agentic.run --list-tasks
```

### Run minimal (validation)

```bash
python -m benchmarks.agentic.run \
  --mode orch \
  --task fibonacci \
  --runs 1
```

### Run complet

```bash
# Mode llm (LLM direct)
python -m benchmarks.agentic.run --mode llm --runs 1

# Mode orch (système complet)
python -m benchmarks.agentic.run --mode orch --runs 1

# Avec variance (3 runs par cellule)
python -m benchmarks.agentic.run --mode orch --runs 3
```

### Options utiles

| Option | Effet |
|---|---|
| `--mode {llm,orch}` | Mode d'exécution |
| `--spec SPEC_ID` | Cibler une spec |
| `--task TASK_ID` | Cibler une tâche |
| `--runs N` | N runs mesurés par cellule |
| `--warmup N` | N warmups jetés |
| `--max-debug N` | Itérations debugger max (mode llm) |
| `--timeout S` | Timeout sandbox par exécution |
| `--no-save` | Ne pas écrire de rapport |
| `-q` | Mode silencieux |

---

## Scoring multi-critères

Le score final est une **moyenne pondérée** de 5 critères (∈ [0, 1]) :

| Critère | Poids | Sens |
|---|---|---|
| `WEIGHT_SANDBOX` | **0.4** | Les tests du LLM passent |
| `WEIGHT_EXTERNAL_TESTS` | **0.4** | Les tests externes passent (vérité terrain) |
| `WEIGHT_TESTS_COUNT` | 0.1 | Nombre de tests ≥ `min_tests` |
| `WEIGHT_NAMING` | 0.05 | Le nom (`function_name` / `class_name`) est respecté |
| `WEIGHT_TYPES` | 0.05 | Présence de type hints ou docstring |

**Total** : 1.0.

**Fallback pénalisant** : si `expected.external_tests` est absent, le
score est **plafonné à 0.3** (pour ne pas récompenser les tâches sans
vérité terrain).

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
4. Le `SandboxResult` porte `passed` (LLM) et `external_passed` (externe).

**Nommage** : le dossier `external_tests/` contient un `conftest.py` avec
`collect_ignore_glob = ["*.py"]` pour éviter que pytest ne les collecte
directement (ils dépendent de `solution.py` qui n'existe pas dans le repo).

---

## Ajouter une spec

Éditer `benchmarks/agentic/specs.json` (mode llm) ou la config
`config/models.json` (mode orch).

```json
{
  "spec_id": "qwen2.5-coder-7b-ollama",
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
| `backend` | `"ollama"` ou `"llama_cpp"` |
| `model_id` | Nom du modèle côté backend |
| `model_path` | GGUF (requis pour `llama_cpp`) |
| `device` | `"cpu"`, `"gpu"`, `"auto"` (déclaratif) |
| `n_gpu_layers` | Override explicite (llama_cpp) |
| `temperature` | Température de génération |
| `max_tokens` | Tokens max par appel |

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

1. **🚨 Alertes** : 7 signaux fixes avec action associée
2. **📊 Résumé par spec** : vue d'ensemble (navigation)
3. **📋 Détail par tâche** : tableau par tâche (décision)
4. **🔍 Détails techniques** : config des specs

### Alertes

| Alerte | Seuil | Action si dépassé |
|---|---|---|
| Markdown strippé | > 20 % | Revoir le prompt coder |
| Désaccord reviewer/sandbox | > 15 % | Désactiver ou revoir le reviewer |
| False positives debugger | > 10 % | Vérifier l'early stop |
| Debugger utilisé | > 50 % | Améliorer le coder |
| Timeout sandbox | > 5 % | Code LLM boucle |
| Erreurs non corrigées | > 30 % | Debugger inefficace |
| Score faible (< 0.5) | absolu | Tâche mal spécifiée |

### Métriques clés

| Métrique | Sens |
|---|---|
| `pass_rate` | Fraction de runs réussis |
| `score_mean` | Score multi-critères moyen (0-1) |
| `score_stdev` | Écart-type du score (variance) |
| `turns_mean` | Itérations moyennes du workflow |
| `errors_fixed_mean` | Erreurs corrigées par run |
| `reviewer_ok_rate` | Taux de verdict "ok" du reviewer |

### Variance

Avec `--runs N` (N > 1), le rapport affiche `score_stdev`. Une valeur
proche de 0 indique un système **déterministe** sur les tâches testées.

**Résultat actuel** (mode orch, `--runs 3`, `temperature=0.0`) :
`score_stdev = 0.0000` sur les 6 tâches.

---

## Résultats de référence

### Mode `orch` (v0.6.6)

| Tâche | `pass_rate` | `score_mean` | `score_stdev` |
|---|---|---|---|
| algo | 1.00 | 0.908 | 0.0000 |
| api | 1.00 | 0.908 | 0.0000 |
| bug_fix | 1.00 | 0.925 | 0.0000 |
| feature | 1.00 | 0.925 | 0.0000 |
| fibonacci | 1.00 | 0.908 | 0.0000 |
| refactor | 1.00 | 0.925 | 0.0000 |

**Interprétation** : les scores proches de 1.0 reflètent un code
**fonctionnellement correct** (les tests externes passent). Le delta
restant (~0.075) vient de `WEIGHT_TYPES` (le code n'a pas
systématiquement type hints + docstring).

---

## Classement pondéré

Après un ou plusieurs runs, lancer le classement :

```bash
# Classement par défaut (quality)
python -m benchmarks.ranking.run

# Classement par vitesse
python -m benchmarks.ranking.run --profile speed

# Lister les profils
python -m benchmarks.ranking.run --list-profiles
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

Voir `sandbox.py` pour les détails.

---

## Structure des sorties

```
benchmarks/agentic/
├── report.md                       Rapport du dernier run
└── runs/
    ├── 2026-09-27_173518.json      Archive horodatée
    ├── 2026-09-26_205742.json      Run de référence
    └── current.json                Symlink vers le dernier

benchmarks/ranking/
├── report.md                       Rapport du dernier classement
└── runs/
    ├── 2026-09-26_150000.json
    └── current.json
```

Les fichiers `runs/*.json` sont **gitignored**. Seul `runs/.gitkeep` est suivi.

---

## Dépannage

### « Aucune spec dans le fichier »

Vérifie que `benchmarks/agentic/specs.json` existe et contient
au moins une spec. Utilise `python -m benchmarks.agentic.run --list-specs`.

### « Failed to load spec »

- **Ollama** : le modèle n'est pas pull → `ollama pull llama3.1:8b`
- **llama.cpp** : le chemin GGUF est faux → vérifier `model_path`

### « External tests not found »

Vérifier que `benchmarks/agentic/tasks/external_tests/<task_id>.py`
existe. Sinon, le score sera plafonné à 0.3.

### « Aucune donnée à classer »

Aucun run n'a été fait, ou `benchmarks/agentic/runs/current.json`
est absent. Lance un benchmark d'abord.

### Le rapport contient des alertes

C'est **normal** au début. Chaque alerte a une action associée.
Traite-les une par une.

---

## Voir aussi

- `doc/BENCHMARK.md` — benchmark simple (vitesse)
- `doc/DIAGNOSTIC_ORCH.md` — architecture du mode orch + bugs corrigés
- `doc/BUGS.md` — dette technique restante
- `prompts/autonomous/*.md` — prompts de production (≠ prompts du benchmark)
