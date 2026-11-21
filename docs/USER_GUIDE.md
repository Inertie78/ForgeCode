# Guide utilisateur — ForgeCode

Guide complet pour utiliser ForgeCode au quotidien.

## Table des matières

1. [Installation](#1-installation)
2. [Configuration](#2-configuration)
3. [Chat interactif](#3-chat-interactif)
4. [Mode autonome](#4-mode-autonome)
5. [Slash commands](#5-slash-commands)
6. [Fichiers et workspace](#6-fichiers-et-workspace)
7. [Modèles LLM supportés](#7-modèles-llm-supportés)
8. [Bonnes pratiques](#8-bonnes-pratiques)
9. [Troubleshooting](#9-troubleshooting)

---

## 1. Installation

### Installation rapide

```bash
pip install forgecode
```

### Avec extras

```bash
pip install "forgecode[memory]"    # mémoire long-terme
pip install "forgecode[ranking]"   # ranking BM25
pip install "forgecode[all]"       # tout sauf dev
```

Voir `docs/INSTALL.md` pour la liste complète des extras.

### Vérification

```bash
forgecode version
forgecode doctor
```

`forgecode doctor` vérifie 8 points : Python, venv, dépendances,
extras, backend LLM, workspace, mémoire, permissions sandbox.

---

## 2. Configuration

### `forgecode init`

Le wizard crée `.forgecode/config.json` dans le projet courant :

```json
{
  "workspace": "workspace",
  "memory_enabled": false,
  "confirmations_enabled": true
}
```

### Configuration globale

La configuration runtime (LLM, modèle, limites) est dans
`config/settings.json` :

```json
{
  "model_provider": "ollama",
  "default_model": "deepseek-coder",
  "max_tokens": 4096,
  "log_level": "INFO"
}
```

ForgeCode lit aussi les variables d'environnement (`FORGECODE_*`).

### Profils d'environnement

- `FORGECODE_ENVIRONMENT=dev` (défaut) : logs verbeux
- `FORGECODE_ENVIRONMENT=prod` : logs minimaux, `DEBUG` interdit
- `FORGECODE_ENVIRONMENT=test` : adapté aux tests

---

## 3. Chat interactif

### Lancer

```bash
forgecode chat
```

### Fonctionnalités

- Streaming token par token
- Slash commands (`/help`, `/clear`, `/exit`)
- Historique de conversation
- Sélection de contexte automatique

### Exemple

```
> /help
Commandes disponibles :
  /help    Affiche cette aide
  /clear   Efface l'historique
  /exit    Quitte le chat

> Explique-moi le fichier src/main.py
[ForgeCode analyse le contexte, sélectionne le fichier, répond]
```

---

## 4. Mode autonome

ForgeCode peut exécuter des tâches complètes (plan → exécution →
review → debug) avec l'orchestrateur multi-agents.

### Depuis le CLI

```bash
forgecode benchmark --task "Ajoute une commande export"
```

### Depuis le code

```python
from forgecode.agents.orchestrator import Orchestrator

orchestrator = Orchestrator()
result = await orchestrator.run("Ajoute une commande export")
```

### Les 4 agents

| Agent | Rôle |
|-------|------|
| **Planner** | Décompose la tâche en étapes |
| **Coding** | Écrit le code (patch) |
| **Reviewer** | Vérifie le code (verdict : approved / rejected) |
| **Debugger** | Corrige les erreurs de test |

### Sécurité

- **Sandbox** : les chemins sont confinés au workspace
- **Permissions** : read / write / execute / delete configurables
- **Confirmations** : demandées avant chaque action risquée
- **Rlimits** : CPU, mémoire, taille de fichier limités

Voir `docs/SANDBOX.md` pour les détails.

---

## 5. Slash commands

### Dans le chat

| Commande | Effet |
|----------|-------|
| `/help` | Aide |
| `/clear` | Efface l'historique |
| `/exit` | Quitte |
| `/memory` | Statistiques mémoire |
| `/config` | Configuration active |

### Dans le CLI

```bash
forgecode version           # version
forgecode config            # config active
forgecode doctor            # diagnostic
forgecode memory stats      # stats mémoire
forgecode memory search "x" # recherche mémoire
forgecode memory prune      # purge
forgecode memory clear      # efface tout
```

---

## 6. Fichiers et workspace

### Workspace

Le workspace est le dossier où ForgeCode lit et écrit. Par défaut :
`workspace/` à la racine du projet.

Tous les chemins sont **relatifs au workspace** et confinés dedans :

```python
sandbox = SandboxManager("workspace/")
path = sandbox.resolve("src/foo.py")   # OK
path = sandbox.resolve("../etc/passwd") # SandboxError
```

### Fichiers protégés

Par défaut, ForgeCode ne touche pas à :

- `.git/`
- `.env`
- `config/`

### Extensions supportées

`.py`, `.js`, `.ts`, `.md`, `.json`, `.yaml`, `.toml`, `.txt`, etc.

---

## 7. Modèles LLM supportés

### Backends

| Backend | Installation | Cas d'usage |
|---------|--------------|-------------|
| **Ollama** | `pip install "forgecode[ollama]"` | Le plus simple |
| **llama.cpp** | `pip install "forgecode[llama-cpp]"` | GGUF, quantification |
| **Transformers** | (défaut Python) | Modèles HuggingFace |
| **vLLM** | (externe) | Serveur haute performance |

### Modèles recommandés

| Modèle | Taille | Usage |
|--------|--------|-------|
| `deepseek-coder` | 6.7B | Coding généraliste |
| `qwen2.5-coder:7b` | 7B | Coding + raisonnement |
| `llama3.1:8b` | 8B | Généraliste |

### Changer de modèle

Édite `config/settings.json` :

```json
{
  "model_provider": "ollama",
  "default_model": "qwen2.5-coder:7b"
}
```

---

## 8. Bonnes pratiques

### Pour le chat

- Sois précis dans tes demandes
- Utilise `/clear` entre deux tâches distinctes
- Active la mémoire long-terme si tu veux que ForgeCode se souvienne

### Pour le mode autonome

- Commence par des tâches simples
- Vérifie les patches avant de les accepter (mode confirmations)
- Lance `pytest` après chaque tâche

### Pour la sécurité

- Garde les confirmations activées (`confirmations_enabled: true`)
- Ne désactive pas la sandbox
- Utilise un venv dédié

### Pour la performance

- Utilise un GPU si possible (`pip install "forgecode[gpu]"`)
- Limite la taille du contexte (`max_tokens`)
- Utilise `-n auto` pour les tests

---

## 9. Troubleshooting

### `forgecode: command not found`

```bash
# Vérifie que le venv est activé
which python
# Réinstalle
pip install -e .
```

### `ModuleNotFoundError: No module named 'X'`

```bash
# Installe l'extra correspondant
pip install "forgecode[memory]"    # chromadb
pip install "forgecode[ranking]"   # rank-bm25
pip install "forgecode[semantic]"  # sentence-transformers
```

### `forgecode doctor` affiche des ✗

Chaque check a un message. Les plus fréquents :

| Check | Message | Correctif |
|-------|---------|-----------|
| Python | version trop ancienne | `python3.11 -m venv .venv` |
| Workspace | inexistant | `forgecode init` |
| Permissions | sandbox KO | Vérifier `workspace/` |

### `pytest` échoue avec `OOM`

C'est un problème de mocks qui s'accumulent. Vérifie que
`pytest-gc-steward` est installé et que `--gc-every 10` est dans
`addopts`. Voir `docs/TESTING.md`.

### Ollama ne répond pas

```bash
ollama serve   # dans un autre terminal
ollama list    # vérifie que le modèle est téléchargé
```

### Autres problèmes

- `docs/FAQ.md` — 10 questions fréquentes
- `docs/INSTALL.md` — installation détaillée
- `docs/SANDBOX.md` — sécurité
- GitHub Issues : https://github.com/Inertie78/ForgeCode/issues
