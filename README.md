# ForgeCode

> Système d'outils agentiques pour assistants IA locaux — 100 % open source en Python.

ForgeCode est un moteur agentique autonome basé sur une architecture multi-agents
et une boucle ReAct avancée. Il permet de :

- **discuter** avec un assistant IA local (Ollama, llama.cpp)
- **orchestrer** plusieurs agents spécialisés (planner, coding, reviewer, debugger)
- **exécuter** des tâches de développement logiciel (patch, test, review, rollback)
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

---

## 🏗️ Architecture

```
src/forgecode/
├── cli/            # CLI unifié (typer) — forge chat/benchmark/rank/config
├── chat/           # chat interactif (runtime, ui, handlers)
├── agents/         # agents spécialisés + orchestrator
├── tools/          # outils (ast, patch, git, web, system)
├── benchmarks/     # benchmarks (agentic, ranking, simple)
├── core/           # config, logger, événements, exceptions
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
Planner → Coding → Reviewer → (Approve / Reject)
Reject → Debugger → Nouveau plan → ...
```

---

## 🧪 Développement

```bash
make lint          # pylint 10.00/10
make test          # 2288 tests
make complexity    # radon + xenon
```

### Structure des tests

```
tests/
├── unit/           # tests unitaires
├── integration/    # tests d'intégration
├── cli/            # tests CLI
├── agents/         # tests agents
├── benchmarks/     # tests benchmarks
└── e2e/            # tests bout-en-bout
```

---

## 📚 Documentation

- [docs/GETTING_STARTED.md](docs/GETTING_STARTED.md) — installation détaillée
- [docs/CLI.md](docs/CLI.md) — référence des commandes `forge`
- [docs/CONFIG.md](docs/CONFIG.md) — configuration
- [docs/BENCHMARK_AGENTIC.md](docs/BENCHMARK_AGENTIC.md) — benchmark agentique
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
