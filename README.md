# ForgeCode

> Système d'outils agentiques pour assistants IA locaux — 100 % open source en Python.

ForgeCode est un moteur agentique autonome basé sur une architecture multi-agents
et une boucle ReAct avancée. Il permet de :

- **discuter** avec un assistant IA local (Ollama, llama.cpp)
- **orchestrer** plusieurs agents spécialisés (planner, coding, reviewer, debugger)
- **exécuter** des tâches de développement logiciel (patch, test, review, rollback)
- **refactorer** du code avec des outils déterministes (`auto_refactor`, `extract_to_file`)
- **vérifier la qualité** automatiquement (pylint + xenon, 3 modes off/warn/strict)
- **benchmarker** les modèles locaux (agentic, ranking pondéré)
- **classer** les modèles par profil (vitesse, qualité, VRAM)

---

## 🚀 Installation

### Prérequis

- Python ≥ 3.11
- Debian/Ubuntu (testé sur Debian 12)
- GPU CUDA optionnel (recommandé pour llama.cpp)

### Installation rapide

```bash
git clone https://github.com/inertie/forgecode.git
cd ForgeCode
python -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
```

### Vérification

```bash
forge --help         # CLI unifié
forge version        # version
forge config         # configuration active
```

---

## 🎯 Utilisation

### Chat interactif

```bash
forge chat           # chat normal
forge chat --auto    # mode autonome
```

### Benchmark agentique

```bash
forge benchmark --list-tasks
forge benchmark --list-specs
forge benchmark --mode orch --runs 3
```

### Bench multi-modèles (recommandé)

```bash
# Bench ciblé sur 7 tâches clés (7b / 14b / 32b)
make bench-multi

# Bench mono-modèle
make bench-7b
make bench-14b
make bench-32b

# Bench mono-tâche
make bench-task TASK=refactor_split MODEL=7b

# Rapport comparatif
make bench-report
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

## 🏗️ Architecture

```
src/forgecode/
├── cli/            # CLI unifié (typer) — forge chat/benchmark/rank/config
├── chat/           # chat interactif (runtime, ui, handlers)
├── agents/         # agents spécialisés + orchestrator
│   └── orchestrator/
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
├── benchmarks/     # benchmarks (agentic, ranking, simple)
│   └── agentic/
│       ├── tasks/              # 16 tâches de bench
│       ├── sandbox/            # exécution isolée (package)
│       ├── scorer/             # scoring pondéré (6 dimensions, package)
│       ├── workflow_orch/      # workflow orchestrateur (package)
│       ├── workflow_llm.py     # workflow LLM direct
│       ├── harness/            # harnais bench (package)
│       ├── report/             # rapports markdown + JSON (package)
│       └── run/                # CLI benchmark (package)
├── core/           # config, logger, quality_config, événements
├── models/         # backends LLM (ollama, llama.cpp), sélection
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

## 🧪 Développement

```bash
make quality       # suite complète : lint + complexity + maintainability + size + test
make lint          # pylint 10.00/10
make test          # 2611 tests
make complexity    # radon + xenon (0 bloc C — dette #35 résolue)
make maintainability
make size
```

### Qualité du projet (2026-10-13)

ForgeCode applique à lui-même la politique qu'il impose à ses patchs :

| Métrique | Valeur |
|---|---|
| Blocs xenon > B | **0** (dette #35 résolue) |
| pylint | **10.00/10** |
| pyright | **0 erreur** |
| Tests | **2611 passed** |

Le chantier #35 a refactoré **16 fichiers** (dont 9 transformés en
packages, 30+ sous-modules) pour ramener tous les blocs sous le rank B.
Voir [docs/QUALITY.md](docs/QUALITY.md) et [docs/BUGS.md](docs/BUGS.md).

### Benchmarks (Makefile)

```bash
make bench-list                        # Lister les tâches
make bench-7b                          # Bench 7b sur 7 tâches clés
make bench-14b                         # Bench 14b
make bench-32b                         # Bench 32b (avec préchargement)
make bench-multi                       # 3 modèles × 7 tâches
make bench-all                         # 3 modèles × 16 tâches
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
│   └── agentic/
│       ├── test_sandbox.py     # 31 tests
│       ├── test_scorer.py      # 44 tests
│       └── test_harness.py
└── e2e/            # tests bout-en-bout
```

---

## 📊 Bench multi-modèles — Résultats

Sur RTX 3060 12 GB (Debian 12, Ryzen 7600X) :

| Modèle | Taille | CPU/GPU | Score moyen | Verdict |
|---|---|---|---|---|
| **qwen2.5-coder:7b-instruct** | 4.7 GB | **100% GPU** | **0.91** | 🥇 Recommandé |
| qwen2.5-coder:14b-instruct-q4_K_M | 9.0 GB | 100% GPU | 0.91 | 🥈 Alternative |
| qwen2.5-coder:32b-instruct-q4_K_M | 21 GB | **50/50 CPU/GPU** | 0.91 (lent) | 🚫 Non viable |

**Conclusion** : sur ForgeCode (tâches structurées + outils déterministes),
**le 7b suffit**. Il est **5× plus rapide** que le 32b et laisse
**7 GB de VRAM** pour les autres rôles (planner, reviewer, architect).

**Config recommandée** : `qwen2.5-coder:7b-instruct` pour le rôle `coding`.

---

## 📚 Documentation

- [docs/GETTING_STARTED.md](docs/GETTING_STARTED.md) — installation détaillée
- [docs/CLI.md](docs/CLI.md) — référence des commandes `forge`
- [docs/CONFIG.md](docs/CONFIG.md) — configuration
- [docs/BENCH.md](docs/BENCH.md) — guide bench agentique + résultats multi-modèles
- [docs/BENCHMARK_AGENTIC.md](docs/BENCHMARK_AGENTIC.md) — benchmark agentique (détails)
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
