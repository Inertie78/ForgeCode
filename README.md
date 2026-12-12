# ForgeCode

> Système d'outils agentiques pour assistants IA locaux — 100 % open source en Python.

ForgeCode est un moteur agentique autonome basé sur une architecture multi-agents
et une boucle ReAct avancée. Il permet de :

- **discuter** avec un assistant IA local (Ollama, llama.cpp)
- **orchestrer** plusieurs agents spécialisés (planner, coding, reviewer, debugger)
- **exécuter** des tâches de développement logiciel (patch, test, review, rollback)
- **refactorer** du code avec des outils déterministes (`auto_refactor`, `extract_to_file`)
- **vérifier la qualité** automatiquement (pylint + xenon, 3 modes off/warn/strict)
- **benchmarker** les modèles locaux (agentic, context ranking, ranking pondéré)
- **classer** les modèles par profil (vitesse, qualité, VRAM)
- **classer les fichiers** d'un workspace par pertinence (lexical, BM25, SBERT, hybride)

---

## 🚀 Installation

### Prérequis

- Python ≥ 3.11
- Debian/Ubuntu (testé sur Debian 12)
- GPU CUDA optionnel (recommandé pour llama.cpp et SBERT)

### Installation rapide

```bash
# Depuis PyPI (recommandé)
pip install forgecode

# Ou depuis les sources
git clone https://github.com/Inertie78/ForgeCode.git
cd ForgeCode
python -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
```

### Vérification

```bash
forgecode --help         # CLI unifié
forgecode version        # version
forgecode doctor         # diagnostic de l'environnement
forgecode config         # configuration active
```

Note : forge reste disponible comme alias de forgecode
(rétrocompatibilité). Les deux binaires sont identiques.


### Démarrage rapide

Voir docs/QUICKSTART.md — ForgeCode en 5 minutes.

---

## 📚 Documentation

| Document | Contenu |
|----------|---------|
| **`docs/QUICKSTART.md`** | ForgeCode en 5 minutes |
| **`docs/USER_GUIDE.md`** | Guide complet (chat, mémoire, sandbox, agents) |
| **`docs/INSTALL.md`** | Installation détaillée (extras, pipx, source) |
| **`docs/FAQ.md`** | 10 questions fréquentes |
| **`docs/TESTING.md`** | Stratégie de test |
| **`docs/SANDBOX.md`** | Sécurité et sandbox |
| **`docs/CONTEXT.md`** | Context Engine (ranking, summarizer) |
| **`docs/MEMORY.md`** | Mémoire long-terme |
| **`docs/INDEXER.md`** | Indexer (compréhension projet) |
| **`docs/PROMPTS.md`** | Système de prompts |
| **`examples/`** | 3 projets d'exemple |

---

## 🎯 Utilisation

### TUI (interface principale)

```/bash
forge                                # TUI interactive (mode autonome)
forge chat --mock-llm                # TUI avec LLM factice (dev/CI)
```

La TUI est l'interface principale de ForgeCode :

- **transcript scrollable** (PgUp/PgDn/molette, auto-follow)
- **status bar** (mode, budget, mémoire, follow, spinner)
- **composer** avec autocomplétion (`/h` → `/help`)

**Slash-commands disponibles** : `/help`, `/status`, `/mode`, `/budget`,
`/run`, `/model list|current|use`, `/files`, `/memory stats|forget|show`,
`/sandbox`, `/quit`, `/exit`.

**Mode headless** (pour scripts/CI) :

```/bash
forge chat --autonomous -p "Add a --verbose flag"
```

---

### Chat interactif

```bash
forge chat                       # chat ReAct normal
forge chat --auto                # chat ReAct autonome (flow.py)
forge chat --autonomous          # chat autonome (AutonomousLoop, bloc 34)
forge chat --autonomous --recall # + mémoire procédurale (SBERT)
forge chat --autonomous --recall -p "Add a --verbose flag"  # one-shot
```

| Flag | Comportement |
|---|---|
| *(aucun)* | Chat ReAct interactif (bloc 31) |
| `--auto` | Chat ReAct autonome (flow.py, `MAX_ITERATIONS=3`) |
| `--autonomous` | `AutonomousLoop` (plan → act → evaluate × N, bloc 34.1) |
| `--recall` | Active `ProceduralMemory` (recall SBERT, ~400 MB, bloc 34.2) |
| `-p/--objective` | Objectif one-shot (mode non-interactif) |

### Benchmark agentique

```bash
forge benchmark --list-tasks
forge benchmark --list-specs
forge benchmark --mode orch --runs 3
```

### Bench multi-modèles (recommandé)

```bash
# Bench 5 configs (7b, 14b, 32b, qwen3_27b, qwen3_30b)
make bench-all-configs

# Bench mono-config
make bench-7b
make bench-14b
make bench-32b
make bench-qwen3-27b
make bench-qwen3-30b

# Bench mono-tâche
make bench-task TASK=refactor_split MODEL=7b

# Rapport comparatif
make bench-report
```

### Context ranking (sélection de fichiers)

```bash
# Bench 4 stratégies (lexical, bm25, sbert, hybrid)
make context-rank

# Bench un modèle SBERT spécifique
make context-rank-sbert-mpnet   # all-mpnet-base-v2
make context-rank-sbert-minilm  # all-MiniLM-L6-v2

# Rapports Markdown + JSON
make context-rank-reports

# Télécharger les modèles SBERT (une seule fois)
make context-rank-download-all
```

### Classement pondéré

```bash
forge rank --list-profiles
forge rank
forge rank --profile speed
```

### Configuration

```bash
forge config          # affichage lisible
forge config --json   # JSON brut
```

### Quality gate

ForgeCode intègre un **quality gate** (pylint + xenon) après chaque patch.
3 modes configurables via `FORGECODE_QUALITY_*` :

| Mode | Comportement |
|---|---|
| `off` | Désactivé |
| `warn` (défaut) | Affiche les warnings, ne bloque pas |
| `strict` | Bloque les patches non conformes |

```bash
# Mode strict (recommandé en production)
export FORGECODE_QUALITY_MODE=strict
```

---

## 🧪 Exemples

Trois projets prêts à l'emploi dans `examples/` :

| Exemple | Description |
|---------|-------------|
| **`examples/python-cli/`** | CLI Python minimal |
| **`examples/fastapi-mini/`** | API FastAPI minimale |
| **`examples/refactor-demo/`** | Fichier monolithique à refactorer |

Chaque exemple a son `README.md` avec les commandes exactes.

---

## 🏗️ Architecture

```
src/forgecode/
├── cli/            # CLI unifié (typer) — forge chat/benchmark/rank/context-rank/config
├── chat/           # chat interactif (runtime, ui, handlers)
├── agents/         # agents spécialisés + orchestrator
│   └── orchestrator/
│       ├── base.py                  # AgentOrchestrator.handle (ReAct) + run_autonomous (bloc 3
│       ├── planner_flow/       # steps_cleanup, plan_validation, flow
│       ├── patch_pipeline/     # pipeline, quality_gate, review
│       ├── handlers/edit/      # handlers EDIT (extract_to_file, auto_refactor)
│       └── tool_registry/      # catalog.py (35+ tools)
├── tools/          # outils (ast, patch, git, web, system)
│   └── system/
│       ├── run_pylint/         # quality gate : pylint 4.x (JSON json2)
│       ├── run_xenon/          # quality gate : radon cc
│       ├── extract_to_file/    # extraction déterministe
│       └── auto_refactor/      # split déterministe (pattern régions)
├── benchmarks/     # benchmarks (agentic, context_ranking, ranking, simple)
│   ├── agentic/
│   │   ├── tasks/              # 13 tâches de bench + external_tests/
│   │   ├── sandbox/            # exécution isolée (package)
│   │   ├── scorer/             # scoring pondéré (6 dimensions, package)
│   │   ├── workflow_orch/      # workflow orchestrateur (package)
│   │   ├── harness/            # harnais bench (package)
│   │   └── report/             # rapports markdown + JSON (package)
│   └── context_ranking/
│       ├── loader.py           # dataset loader (30 queries)
│       ├── metrics.py          # hit@k, MRR, nDCG
│       ├── ranker.py           # benchmark runner
│       ├── report.py           # Markdown + JSON
│       └── run.py              # CLI forge context-rank
├── core/
│   ├── config.py                # config, logger, quality_config
│   ├── agent/                   # AutonomousLoop, Budget, LoopResult (bloc 34.1)
│   ├── planning/                # AutonomousPlanner, SemanticEvaluator (blocs 31-32)
│   └── context/                 # Context Engine (scan → ranking → assemblage)
│       └── ranking/             # lexical, bm25, sbert, hybrid
├── models/         # backends LLM (ollama, llama.cpp), sélection
├── memory/
│   ├── procedural.py            # ProceduralMemory (bloc 33)
│   └── plan_record.py           # PlanRecord (bloc 33)
├── memory/         # mémoire court terme
├── languages/      # registres par langage
├── sandbox/        # exécution isolée
├── utils/          # helpers (ast, files, json, prompts, templates)
├── plugins/        # plugins
└── prompts/        # prompts (autonomous, react, global)
```

### Boucle ReAct

```
while not done:
    Thought
    Action
    ActionInput
    Observation
    Reflection
```

### Orchestrateur

```
Planner → StepsCleanup → Coding → auto_refactor / extract_to_file
        → QualityGate → Reviewer → (Approve / Reject)
Reject → Debugger → Nouveau plan → ...
```

### Pipeline complet (Phase B)

```
planner → StepsCleanup → extract_to_file → auto_refactor
       → write_file → quality_gate → finish
```

---

## 🔧 Outils déterministes

ForgeCode utilise des **outils déterministes** pour compenser les limites
des LLM locaux sur les tâches structurelles :

| Outil | Rôle |
|---|---|
| `extract_to_file` | Extrait du code d'un fichier source vers un fichier cible (prompt LLM strict) |
| `auto_refactor` | Split déterministe des fonctions complexes (pattern guards + régions) |
| `run_pylint` | Lint structuré (JSON json2, score 0-10) |
| `run_xenon` | Complexité cyclomatique (radon cc, rangs A-F) |

**`auto_refactor`** est particulièrement important : le LLM ne réduit
**pas** la complexité cyclomatique de manière fiable. Le tool fait le
travail de manière **déterministe** :

- Détection AST des fonctions avec `rank > max_rank`
- Pattern "guards + corps" (v1) ou "régions" (v2, #29-bis)
- Split en helpers `_check_N` de rank A
- Héritage transitif des setups entre régions

**Résultat** : `_is_valid_check` (cc=11, rank C) → 4 helpers de rank A.

---

## 🔄 Boucle agent complète (bloc 34)

ForgeCode expose deux modes d'exécution :

| Mode | Point d'entrée | Boucle | Cas d'usage |
|---|---|---|---|
| **ReAct** | `AgentOrchestrator.handle` | `flow.py` (`MAX_ITERATIONS=3`) | Chat interactif classique |
| **AutonomousLoop** | `AgentOrchestrator.run_autonomous` | `AutonomousLoop` (bloc 34.1) | Objectif one-shot, plan → act → evaluate × N |

### `AutonomousLoop` — plan → act → evaluate → iterate

La boucle agent de haut niveau : `objective → [plan → execute → evaluate] × N`.

**Composants** (blocs 31-34) :

| Bloc | Composant | Rôle |
|---|---|---|
| 31 | `AutonomousPlanner` | Décompose un objectif en `Plan` (LLM) |
| 32 | `SemanticEvaluator` | Juge si le diff satisfait l'objectif |
| 33 | `ProceduralMemory` | Persiste les plans réussis (SBERT + ChromaDB) |
| 34.1 | `AutonomousLoop` | Orchestre la boucle + budget |
| 34.2 | `recall` dans le planner | Injecte les plans similaires dans le prompt |
| 34.3 | `run_autonomous` | Point d'entrée prod |

### Budget & escalade

| Limite | Défaut | Configurable |
|---|---|---|
| Itérations | 10 | `Budget(max_iterations=...)` |
| Secondes | 600 | `Budget(max_seconds=...)` |
| Tokens | 100 000 | `Budget(max_tokens=...)` |

**Escalade** : après 3 échecs consécutifs (`K=3`), la boucle escalade (`escalation_reason="max_iterations_exceeded"`) et rend un `LoopResult` immuable avec `final_satisfied=False`.

### Mémoire procédurale (`recall`)

Quand `enable_procedural_memory=True` :

1. **Chaque succès** → `ProceduralMemory.remember(PlanRecord)` (D34.1-06).
2. **Chaque plan** → `ProceduralMemory.recall(objective, k=3)` (D34.2).
3. **Le prompt** contient une section `**SIMILAR PLANS**` avec les 3 plans les plus proches (D34.2-01).

**Coût** : SBERT ~400 MB. **Opt-in explicite** (`--recall` ou `enable_procedural_memory=True`).

### Exemple : smoke test grandeur nature

```bash
# 1. Workspace propre
mkdir /tmp/forgecode-smoke && cd /tmp/forgecode-smoke
git init && echo "# smoke" > README.md && git add . && git commit -m init

# 2. Run 1 — mémoire vide
forge chat --autonomous --recall -p "Add a new file-diff agent to the existing LangChain project."

# 3. Vérifier la mémoire
python -c "
from forgecode.memory.procedural import build_default_procedural_memory
import asyncio
print(asyncio.run(build_default_procedural_memory().stats()))
"
# → {'total': 1, 'corrupted_seen': 0}

# 4. Run 2 — recall activé (le prompt contient SIMILAR PLANS)
forge chat --autonomous --recall -p "Add a new file-diff agent to the existing LangChain project."

---

## 🧪 Développement

```bash
make quality       # suite complète : lint + complexity + maintainability + size + test
make lint          # pylint 10.00/10
make test          # 2887 tests
make complexity    # radon + xenon (0 bloc C — dette #35 résolue)
make maintainability
make size
```

### Qualité du projet (2026-10-18)

ForgeCode applique à lui-même la politique qu'il impose à ses patchs :

| Métrique | Valeur |
|---|---|
| Blocs xenon > B | **0** (dette #35 résolue) |
| pylint | **10.00/10** |
| pyright | **0 erreur, 0 warning** |
| Tests | **2887 passed** |

### Qualité du projet (2026-12-02)

| Métrique | Valeur |
|---|---|
| Blocs xenon > B | **0** (dette #35 résolue) |
| pylint | **10.00/10** |
| pyright | **0 erreur, 0 warning** |
| Tests | **3392 passed** |

Le chantier #35 a refactoré **16 fichiers** (dont 9 transformés en
packages, 30+ sous-modules) pour ramener tous les blocs sous le rank B.
Voir [docs/QUALITY.md](docs/QUALITY.md) et [docs/BUGS.md](docs/BUGS.md).

### Makefile splitté (v0.8.6+)

Le `Makefile` est splitté en `make/*.mk` :

| Fichier | Contenu |
|---------|---------|
| `make/variables.mk` | Variables globales (`SRC`, `PYTHON`, `OLLAMA_ENV`) |
| `make/docker.mk` | Docker services + health + ollama |
| `make/quality.mk` | pylint, xenon, radon |
| `make/tests.mk` | pytest + automated |
| `make/bench.mk` | Bench agentique (5 configs) |
| `make/context-rank.mk` | Context ranking (4 stratégies) |
| `make/clean.mk` | clean, reset |

### Benchmarks (Makefile)

```bash
make bench-list                        # Lister les tâches
make bench-7b                          # Bench 7b sur 13 tâches
make bench-14b                         # Bench 14b
make bench-32b                         # Bench 32b (avec préchargement)
make bench-qwen3-27b                   # Bench qwen3.6:27b
make bench-qwen3-30b                   # Bench qwen3-coder:30b
make bench-all-configs                 # 5 configs × 13 tâches (~26h)
make bench-task TASK=X MODEL=7b        # Une tâche + un modèle
make bench-report                      # Tableau comparatif
make bench-clean                       # Nettoyer les runs
```

### Structure des tests

```
tests/
├── unit/           # tests unitaires
├── integration/    # tests d'intégration
├── cli/            # tests CLI
├── agents/         # tests agents
├── benchmarks/     # tests benchmarks
│   ├── agentic/
│   └── context_ranking/
└── e2e/            # tests bout-en-bout
```

---

## 📊 Bench multi-modèles — Résultats

Sur RTX 3060 12 GB (Debian 12, Ryzen 7600X) :

### Bench agentique — 5 configs × 13 tâches (2026-10-18)

| Modèle | Taille | Score | External | Énergie | Verdict |
|--------|--------|-------|----------|---------|---------|
| **qwen2.5-coder:7b-instruct** | 4.7 GB | **0.881** | **13/13** | **18.1 Wh** | 🥇 **Recommandé** |
| qwen2.5-coder:32b-instruct-q4_K_M | 19 GB | 0.881 | 13/13 | 47.0 Wh | 🥈 Égal mais 2.6× énergie |
| qwen2.5-coder:14b-instruct-q4_K_M | 9.0 GB | 0.790 | 10/13 | 21.2 Wh | 🥉 Moins bon que 7b |
| qwen3-coder:30b (MoE) | 18 GB | 0.799 | 10/13 | 19.7 Wh | ⚠️ Moins bon que 7b |
| qwen3.6:27b-q4_K_M | 17 GB | **0.504** | **4/13** | 84.2 Wh | ❌ **Cassé** (tool calling) |
**Conclusion** : sur ForgeCode (tâches structurées + outils déterministes),
**le 7b suffit**. Il est **5× plus rapide** que le 32b et laisse
**7 GB de VRAM** pour les autres rôles (planner, reviewer, architect).

**Config recommandée** : `qwen2.5-coder:7b-instruct` pour le rôle `coding`.

**⚠️ `qwen3.6:27b`** : **tool calling cassé via Ollama**. Le modèle répond
mais n'émet pas de tool calls valides (parser `qwen3.5` inadapté). Score
~0.03 sur `fibonacci` (vs 0.908 pour 7B). **Ne pas utiliser** pour le
workflow agentique.

### Context ranking (30 queries)

| Strategy | hit@1 | hit@3 | hit@5 | mrr | ndcg@10 |
|----------|-------|-------|-------|-----|---------|
| `lexical` | 0.300 | 0.500 | 0.500 | 0.407 | 0.461 |
| `bm25` | 0.067 | 0.433 | 0.567 | 0.260 | 0.345 |
| **`sbert` (mpnet)** | **0.500** | **0.700** | **0.800** | **0.614** | **0.682** |
| `hybrid` | 0.333 | 0.600 | 0.667 | 0.483 | 0.537 |

**Conclusion** : `sbert` avec `all-mpnet-base-v2` gagne sur **toutes**
les métriques. Décisions D-RANK-1 (`sbert` par défaut) et D-RANK-4
(`all-mpnet-base-v2` par défaut).

---

## 📚 Documentation

- [docs/GETTING_STARTED.md](docs/GETTING_STARTED.md) — installation détaillée
- [docs/CLI.md](docs/CLI.md) — référence des commandes `forge`
- [docs/CONFIG.md](docs/CONFIG.md) — configuration
- [docs/CONTEXT.md](docs/CONTEXT.md) — Context Engine (ranking, SBERT, cache)
- [docs/BENCHMARK_AGENTIC.md](docs/BENCHMARK_AGENTIC.md) — benchmark agentique (détails, 5 configs)
- [docs/BENCHMARK.md](docs/BENCHMARK.md) — benchmark simple
- [docs/DIAGNOSTIC_ORCH.md](docs/DIAGNOSTIC_ORCH.md) — diagnostic orchestrateur
- [docs/QUALITY.md](docs/QUALITY.md) — quality gate (lint, complexité, tests)
- [docs/BUGS.md](docs/BUGS.md) — dette technique
- [docs/CHANGELOG.md](docs/CHANGELOG.md) — historique

---

## 📦 CUDA runtime (llama-cpp-python)

Le venv est configuré pour utiliser CUDA 13.4 via `LD_LIBRARY_PATH`
(dans `.venv/bin/activate`).

Si tu recrées le venv, ajoute :

```bash
export LD_LIBRARY_PATH=/usr/local/cuda-13.4/lib64:$LD_LIBRARY_PATH
```

---

## 📄 Licence

MIT — voir [LICENSE](LICENSE).
