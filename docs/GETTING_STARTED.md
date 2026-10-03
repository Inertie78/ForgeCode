# Démarrage rapide — ForgeCode

Guide d'installation et de première utilisation.

---

## 1. Prérequis

- **Python** ≥ 3.11
- **Debian 12** / Ubuntu 22.04+ (ou autre Linux récent)
- **Ollama** ≥ 0.30 (pour les LLMs locaux)
- **GPU CUDA** optionnel (recommandé pour llama.cpp)
  - RTX 3060 12 GB : OK pour des modèles 7B-13B quantifiés

---

## 2. Installation

### 2.1 Cloner le dépôt

```bash
git clone https://github.com/inertie/forgecode.git
cd ForgeCode
```

### 2.2 Créer le venv

```bash
python -m venv .venv
source .venv/bin/activate
```

### 2.3 Installer ForgeCode

```bash
pip install -e ".[dev]"
```

Cela installe :
- ForgeCode et ses dépendances (`typer`, `rich`, `pydantic`, `aiohttp`, `httpx`, `numpy`, `aiofiles`)
- Les outils de développement (`pytest`, `pylint`, `radon`, `xenon`, `pre-commit`)
- La commande `forge` dans le PATH du venv

### 2.4 Vérifier

```bash
forge --help
forge version
```

Attendu :
```
ForgeCode 0.7.0
Python 3.11.x
```

---

## 3. Configuration

### 3.1 Fichiers d'environnement

ForgeCode utilise `.env.{ENVIRONMENT}` à la racine du projet :

- `.env.dev` — développement (défaut)
- `.env.debug` — debug verbeux
- `.env.test` — tests
- `.env.prod` — production
- `.env.example` — template (fallback)

### 3.2 Variables principales

| Variable | Description | Défaut |
|---|---|---|
| `FORGECODE_ENVIRONMENT` | Profil (dev/debug/prod/test) | `dev` |
| `LOG_LEVEL` | Niveau de log | `INFO` |
| `LOG_JSON` | Logs au format JSON | `False` |
| `DEFAULT_MODEL` | Modèle par défaut | `deepseek-coder` |
| `CONTEXT_WINDOW` | Fenêtre de contexte | `16384` |
| `ALLOW_SHELL_COMMANDS` | Autoriser les commandes shell | `True` |

### 3.3 Vérifier la configuration

```bash
forge config
forge config --json
```

---

## 4. Premier chat

```bash
forge chat
```

Le chat charge les modèles Ollama disponibles et démarre une session interactive.

Commandes internes disponibles dans le chat :
- `/help` — aide
- `/model` — changer de modèle
- `/logs` — voir les logs
- `/quit` — quitter

### Mode autonome

```bash
forge chat --auto
```

En mode autonome, l'assistant enchaîne les itérations sans intervention.

---

## 5. Premier benchmark

### 5.1 Lister les tâches et specs

```bash
forge benchmark --list-tasks
forge benchmark --list-specs
```

### 5.2 Lancer un benchmark rapide

```bash
# Une seule tâche, un seul run (debug)
forge benchmark --task algo --runs 1

# Benchmark complet (6 tâches × 3 runs)
forge benchmark --mode orch --runs 3
```

### 5.3 Classement pondéré

```bash
forge rank --list-profiles
forge rank
```

---

## 6. Développement

### 6.1 Tests

```bash
make test              # tous les tests
pytest -q              # idem
pytest tests/core/     # un dossier
pytest -k "test_config"  # pattern
```

### 6.2 Lint

```bash
make lint              # pylint 10.00/10
make complexity        # radon + xenon
```

### 6.3 Pre-commit

```bash
pre-commit install     # installer les hooks
pre-commit run --all-files
```

---

## 7. Structure du projet

```
ForgeCode/
├── src/forgecode/       # package principal
│   ├── cli/             # CLI unifié forge
│   ├── chat/            # chat interactif
│   ├── agents/          # agents + orchestrator
│   ├── tools/           # outils (ast, patch, git, web, system)
│   ├── benchmarks/      # benchmarks
│   ├── core/            # config, logger, événements
│   ├── models/          # backends LLM + sélection
│   ├── memory/          # mémoire court terme
│   ├── languages/       # registres par langage
│   ├── sandbox/         # exécution isolée
│   ├── utils/           # helpers
│   ├── plugins/         # plugins
│   └── prompts/         # prompts
├── config/              # config utilisateur (JSON)
├── docs/                # documentation
├── scripts/             # scripts utilitaires
├── tests/               # tests
├── main.py              # shim compatibilité
├── Makefile
└── pyproject.toml
```

---

## 8. Dépannage

### `forge: command not found`

Le venv n'est pas activé, ou `pip install -e .` n'a pas été lancé :
```bash
source .venv/bin/activate
pip install -e ".[dev]"
```

### `ModuleNotFoundError: No module named 'forgecode'`

Vérifier que le venv est activé et que `pip install -e .` a bien tourné :
```bash
pip show forgecode
```

### Warnings `.env` au démarrage

Vérifier que `.env.dev` existe à la racine :
```bash
ls -la .env.dev
```

Sinon :
```bash
cp .env.example .env.dev
```

### CUDA / llama.cpp

Voir la section CUDA dans le [README](../README.md).
