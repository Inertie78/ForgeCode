# Installation de ForgeCode

Ce document décrit les méthodes d'installation de ForgeCode.

## Prérequis

- **Python 3.11 ou supérieur** (3.11 recommandé, 3.12 non testé)
- **pip** (inclus avec Python)
- Système : Linux, macOS, ou Windows (WSL recommandé)

## Méthode 1 — Installation rapide (pip)

```bash
pip install forgecode
```

Vérifie l'installation :

```bash
forgecode version
# ou
forge version
```

Les deux commandes pointent vers le même binaire (`forgecode` est le nom
cible, `forge` est conservé pour la rétrocompatibilité).

## Méthode 2 — Installation avec extras

ForgeCode a des dépendances optionnelles regroupées en extras :

| Extra | Contenu | Usage |
|-------|---------|-------|
| `ollama` | Client Ollama | Backend LLM local |
| `llama-cpp` | llama-cpp-python | Backend LLM local (GGUF) |
| `vector` | chromadb | Vector store (mémoire) |
| `gpu` | torch + nvidia-ml-py | Monitoring GPU |
| `semantic` | sentence-transformers | Ranking sémantique |
| `ranking` | rank-bm25 | Ranking lexical BM25 |
| `memory` | sentence-transformers + chromadb | Mémoire long-terme |
| `dev` | pytest, pylint, pyright, xenon, build, twine | Développement |
| `all` | Union de tous les extras runtime (sauf dev) | Installation complète |

Exemples :

```bash
# Backend Ollama uniquement
pip install "forgecode[ollama]"

# Mémoire long-terme (SBERT + Chroma)
pip install "forgecode[memory]"

# Tout sauf dev
pip install "forgecode[all]"

# Environnement de dev complet
pip install "forgecode[dev]"
```

## Méthode 3 — Installation depuis les sources

```bash
git clone https://github.com/Inertie78/ForgeCode.git
cd ForgeCode
pip install -e .
```

Mode editable : les modifications du code source sont prises en compte
immédiatement, sans réinstallation.

## Méthode 4 — Installation isolée (pipx)

Pour installer ForgeCode comme un outil global isolé :

```bash
pipx install forgecode
```

Vérifie :

```bash
forgecode version
```

## Vérification post-installation

```bash
# Version
forgecode version

# Aide
forgecode --help

# Liste des commandes
forgecode --help | grep -E "^\s+(chat|benchmark|rank|context-rank|config|version|memory|summary)"
```

## Désinstallation

```bash
pip uninstall forgecode
```

Ou avec pipx :

```bash
pipx uninstall forgecode
```

## Troubleshooting

### `forgecode: command not found`

Le binaire est installé dans le `bin/` de ton environnement Python.
Vérifie que ce dossier est dans ton `PATH` :

```bash
python -c "import sysconfig; print(sysconfig.get_path('scripts'))"
```

### `pip install forgecode` échoue sur `llama-cpp-python`

`llama-cpp-python` nécessite une compilation native (CMake, compilateur C++).
Deux options :

1. Installer sans l'extra : `pip install forgecode`
2. Installer séparément : `pip install "forgecode[ollama]"` (backend Ollama,
   pas de compilation)

### Conflit de version Python

ForgeCode nécessite Python 3.11+. Vérifie :

```bash
python --version
```

Si tu as plusieurs versions, utilise un venv explicite :

```bash
python3.11 -m venv .venv
source .venv/bin/activate
pip install forgecode
```
