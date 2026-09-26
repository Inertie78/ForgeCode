# Benchmark agentique ForgeCode

Documentation du benchmark agentique (Phase 1 de la Phase 3).

---

## Vue d'ensemble

ForgeCode dispose de **3 benchmarks** complémentaires :

| Benchmark | Mesure | Compare |
|---|---|---|
| `benchmarks/simple/` | Vitesse + qualité brute d'un modèle | Backends (Ollama vs llama.cpp) |
| `benchmarks/agentic/` | Performance du **système complet** | Specs × tâches |
| `benchmarks/ranking/` | Classement pondéré | Specs sur profils |

Ce document couvre le **benchmark agentique** (workflow multi-agents)
et son **classement** (ranking).

---

## Architecture

````
benchmarks/agentic/
├── protocols.py         Protocole LLMProtocol (typage structurel)
├── roles.py             5 rôles : planner, coder, tester, debugger, reviewer
├── sandbox.py           Exécution isolée du code généré
├── scorer.py            Score multi-critères + diagnostics par étape
├── workflow_llm.py      Orchestration du workflow (LLM direct)
├── spec.py              Spécifications déclaratives des LLMs
├── specs.json           3 specs fournies par défaut
├── harness.py           Orchestration multi-specs × multi-tâches
├── report.py            Rapport markdown + alertes
├── run.py               CLI
└── tasks/               6 tâches JSON
````

### Workflow exécuté

````
planner → coder → tester → sandbox
                              ↓
                         (si échec)
                              ↓
                    debugger → sandbox  (boucle max 3×)
                              ↓
                         reviewer
                              ↓
                          scorer
````

---

## Installation

Aucune. Le benchmark utilise le venv existant.

**Pré-requis** :

- Ollama en écoute sur `http://localhost:11434`
- (Optionnel) llama.cpp avec CUDA pour les specs GPU

**Vérifications rapides** :

````bash
curl -s http://localhost:11434/api/tags | \
  python -c "import sys, json; print('Models:', len(json.load(sys.stdin)['models']))"

python -c "from llama_cpp import llama_cpp; print('CUDA:', llama_cpp.llama_supports_gpu_offload())"
````

---

## Utilisation

### Lister les specs / tâches

````bash
python -m benchmarks.agentic.run --list-specs
python -m benchmarks.agentic.run --list-tasks
````

### Run minimal (validation)

````bash
python -m benchmarks.agentic.run \
  --spec llama3.1-8b-q4km-ollama \
  --task fibonacci \
  --runs 1 \
  --warmup 0
````

### Run complet

````bash
python -m benchmarks.agentic.run --runs 1
````

### Run par spec

````bash
python -m benchmarks.agentic.run --spec llama3.1-8b-q4km-llamacpp-gpu
````

### Options utiles

| Option | Effet |
|---|---|
| `--spec SPEC_ID` | Cibler une spec |
| `--task TASK_ID` | Cibler une tâche |
| `--runs N` | N runs mesurés par cellule |
| `--warmup N` | N warmups jetés |
| `--max-debug N` | Itérations debugger max |
| `--timeout S` | Timeout sandbox par exécution |
| `--no-save` | Ne pas écrire de rapport |
| `-q` | Mode silencieux |

---

## Ajouter une spec

Éditer `benchmarks/agentic/specs.json` :

````json
{
  "spec_id": "qwen2.5-coder-7b-ollama",
  "backend": "ollama",
  "model_id": "qwen2.5-coder:7b",
  "device": "auto",
  "temperature": 0.0,
  "max_tokens": 1024
}
````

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

**Comparabilité** : pour comparer 2 backends, utilise **le même modèle**
avec des `spec_id` différents (ex : `llama3.1-8b-q4km-ollama` et
`llama3.1-8b-q4km-llamacpp-gpu`).

---

## Ajouter une tâche

Créer `benchmarks/agentic/tasks/<id>.json` :

````json
{
  "id": "my_task",
  "description": "Description pour le planner.",
  "initial_code": "",
  "expected": {
    "function_name": "my_func",
    "class_name": "",
    "test_file": "tests/test_my_func.py",
    "min_tests": 2
  },
  "config": {
    "temperature": 0.0,
    "max_tokens": 1024
  }
}
````

**Champs `expected`** (utilisés par le scorer) :

| Champ | Utilisé pour |
|---|---|
| `function_name` | Vérifier `def <name>(` dans le code |
| `class_name` | Vérifier `class <name>` (pour refactor POO) |
| `test_file` | Information (non validé) |
| `min_tests` | Nombre minimum de tests attendus |

**`initial_code`** : si non vide, le planner et le coder reçoivent
le code existant pour le corriger/refactorer.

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
| `turns_mean` | Itérations moyennes du workflow |
| `errors_fixed_mean` | Erreurs corrigées par run |
| `reviewer_ok_rate` | Taux de verdict "ok" du reviewer |

---

## Classement pondéré

Après un ou plusieurs runs, lancer le classement :

````bash
# Classement par défaut (quality)
python -m benchmarks.ranking.run

# Classement par vitesse
python -m benchmarks.ranking.run --profile speed

# Lister les profils
python -m benchmarks.ranking.run --list-profiles
````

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

Voir `sandbox.py` pour les détails.

---

## Structure des sorties

````
benchmarks/agentic/
├── report.md                       Rapport du dernier run
└── runs/
    ├── 2026-09-26_103045.json      Archive horodatée
    ├── 2026-09-26_141210.json
    └── current.json                Symlink vers le dernier

benchmarks/ranking/
├── report.md                       Rapport du dernier classement
└── runs/
    ├── 2026-09-26_150000.json
    └── current.json
````

Les fichiers `runs/*.json` sont **gitignored**. Seul `runs/.gitkeep` est suivi.

---

## Dépannage

### « Aucune spec dans le fichier »

Vérifie que `benchmarks/agentic/specs.json` existe et contient
au moins une spec. Utilise `python -m benchmarks.agentic.run --list-specs`.

### « Failed to load spec »

- **Ollama** : le modèle n'est pas pull → `ollama pull llama3.1:8b`
- **llama.cpp** : le chemin GGUF est faux → vérifier `model_path`

### « Aucune donnée à classer »

Aucun run n'a été fait, ou `benchmarks/agentic/runs/current.json`
est absent. Lance un benchmark d'abord.

### Le rapport contient des alertes

C'est **normal** au début. Chaque alerte a une action associée.
Traite-les une par une.

---

## Voir aussi

- `doc/BENCHMARK.md` — benchmark simple (vitesse)
- `prompts/autonomous/*.md` — prompts de production (≠ prompts du benchmark)
