# ForgeCode — Cheatsheet

Commandes utiles au quotidien. À garder sous la main.

---

## Tests

```
# Suite complète (~5 min)
pytest

# Tests rapides (sans E2E, ~30s)
pytest -x --ignore=tests/e2e

# Une catégorie
pytest tests/core/ -v
pytest tests/agents/ -v
pytest tests/tools/ -v
pytest tests/benchmarks/ -v

# Un seul fichier
pytest tests/core/test_context_tokenizer.py -v

# Un seul test
pytest tests/core/test_context_tokenizer.py::TestTokenBudget::test_effective_with_defaults -v

# Avec coverage
pytest --cov=forgecode --cov-report=term-missing

# Tests E2E uniquement
pytest tests/e2e/ -v

# Bench de régression (temps)
python scripts/bench_tests.py
```

---

## Qualité

```
# Pre-commit (les 7 hooks)
pre-commit run --all-files

# Pylint (score ≥ 10 requis)
pylint src/forgecode/

# Pyright (0 erreur requis)
pyright src/forgecode/

# Xenon (0 bloc C requis)
xenon --max-absolute B --max-modules B src/forgecode/

# Ruff (lint rapide)
ruff check src/forgecode/

# Black (formatage)
black src/forgecode/ tests/
```

---

## Chat interactif

```
# Lancer le chat (mode interactif)
python -m forgecode chat

# Lancer en mode autonome
python -m forgecode chat --auto

# Ou via l'entry point (si installé)
forgecode chat
```

### Slash commands

```
/help              Aide globale
/reset             Réinitialise la session
/clear             Efface l'écran
/files             Liste les fichiers chargés
/context           Affiche le contexte actuel
/models            Liste les modèles
/model use <name>  Change de modèle
/memory            Affiche l'état mémoire
/plan              Affiche le plan courant
/auto <prompt>     Lance en mode autonome
/exit              Quitte
```

---

## Modèles

### Installation (première fois)

```
# Modèles Ollama (principaux)
ollama pull qwen2.5-coder:14b       # ~9 Go    (planner, architect)
ollama pull deepseek-coder-v2:16b   # ~10 Go   (coding)
ollama pull deepseek-r1:14b         # ~9 Go    (reasoning, debugger, analysis)
ollama pull deepseek-r1:7b          # ~4,7 Go  (reasoning_light)
ollama pull phi3:medium             # ~7 Go    (fallback)

# Embeddings (pour RAG / Continue.dev)
ollama pull nomic-embed-text        # ~300 Mo

# Le reviewer tourne en llama.cpp (pas Ollama) :
# GGUF déjà présent : /media/inertie/weights/models/gguf/Llama-3.1-8B-Instruct-Q4_K_M.gguf
```

### Vérification

```
# Modèles installés
ollama list

# Modèles actuellement chargés en VRAM
ollama ps

# VRAM disponible
nvidia-smi

# Surveiller la VRAM
watch -n 1 nvidia-smi
```

### Test rapide

```
# Planner (JSON)
ollama run qwen2.5-coder:14b "Generate a JSON plan to rename foo to bar"

# Coding
ollama run deepseek-coder-v2:16b "Écris une fonction factorielle en Python"

# Debugger (reasoning)
ollama run deepseek-r1:14b "Debug this: def add(a, b): return a - b"

# Fallback léger
ollama run phi3:medium "Say hello"

# Forcer le déchargement d'un modèle
curl http://localhost:11434/api/generate \
     -d '{"model": "qwen2.5-coder:14b", "keep_alive": 0}'
```

### Config ForgeCode

Le fichier `config/forgecode.models.json` mappe les rôles aux modèles :

| Rôle | Modèle | Backend | Taille | Tier |
|------|--------|---------|--------|------|
| planner | qwen2.5-coder:14b | ollama | ~9 Go | heavy |
| coding | deepseek-coder-v2:16b | ollama | ~10 Go | heavy |
| reasoning | deepseek-r1:14b | ollama | ~9 Go | heavy |
| reasoning_light | deepseek-r1:7b | ollama | ~4,7 Go | core |
| debugger | deepseek-r1:14b | ollama | ~9 Go | heavy |
| analysis | deepseek-r1:14b | ollama | ~9 Go | heavy |
| reviewer | llama3.1-8b GGUF | llama_cpp | ~5 Go | core |
| architect | qwen2.5-coder:14b | ollama | ~9 Go | heavy |
| fallback | phi3:medium | ollama | ~7 Go | ephemeral |

**Note VRAM** : la politique mono-instance d'Ollama fait qu'un
seul modèle Ollama est chargé à la fois. Le reviewer (llama.cpp)
avec `n_ctx=8192` prend ~6 Go → **ne peut pas cohabiter** avec
un 14B Ollama (~9 Go) : 9 + 6 = 15 Go → **dépasse les 12 Go**
de la RTX 3060. Le `ModelManager` gère l'éviction automatique.

### Mapping agents → modèles

| Agent | Rôle utilisé | Modèle réel |
|-------|--------------|-------------|
| PlannerAgent | planner | qwen2.5-coder:14b |
| CodingAgent | coding | deepseek-coder-v2:16b |
| DebuggerAgent | debugger | deepseek-r1:14b |
| ReviewerAgent | reviewer | llama3.1-8b (llama.cpp) |
| ReviewerStrictAgent | reviewer | llama3.1-8b (llama.cpp) |
| ArchitectAgent | architect | qwen2.5-coder:14b |
| AnalysisAgent | analysis | deepseek-r1:14b |
| Fallback général | fallback | phi3:medium |

---

## Benchmarks

```
# Bench simple (plan, code, review)
python -m forgecode.benchmarks.simple.run

# Bench agentique (LLM direct)
python -m forgecode.benchmarks.agentic.run

# Bench agentique (mode orch)
python -m forgecode.benchmarks.agentic.run --mode orch

# Classement pondéré
python -m forgecode.benchmarks.ranking.run

# Lister les specs disponibles
python -m forgecode.benchmarks.agentic.run --list-specs
python -m forgecode.benchmarks.agentic.run --list-tasks
```

---

## Configuration

```
# Voir la config active
python -m forgecode config

# Config au format JSON
python -m forgecode config --json

# Fichiers de config
cat config/forgecode.models.json     # modèles
cat config/settings.json              # runtime
cat .env.dev                          # env dev
```

---

## Git (workflow projet)

```
# État
git status
git log --oneline -5

# Avant un commit : pre-commit passe automatiquement
# S'il corrige des fichiers, il faut re-add et re-commit
git add -A
git commit -m "feat(scope): description courte

- Détail 1
- Détail 2"

# Push
git push origin master
```

### Convention de commit

```
feat(scope): nouvelle fonctionnalité
fix(scope): correction de bug
docs(scope): documentation
chore(scope): tâche de maintenance
test(scope): ajout de tests
refactor(scope): refactoring sans changement de comportement
ci: configuration CI
```

Scopes courants : `context`, `agents`, `tools`, `memory`, `bench`, `cli`, `docs`, `lint`.

---

## Dépannage

### Un test E2E échoue

```
# Reproduire en isolé avec verbose
python test_forgecode_automated.py --test filesystem -v

# Regarder le rapport JSON
cat workspace/test_report.json | jq '.failed_tests'

# Vérifier la VRAM pendant l'exécution
watch -n 1 nvidia-smi
```

### Un modèle ne se charge pas

```
# Vérifier Ollama
systemctl status ollama
ollama list

# Vérifier la VRAM
nvidia-smi

# Forcer le déchargement d'Ollama
curl http://localhost:11434/api/generate \
     -d '{"model": "qwen2.5-coder:14b", "keep_alive": 0}'
```

### Pre-commit échoue

```
# Voir les hooks qui échouent
pre-commit run --all-files --verbose

# Le hook a corrigé un fichier → re-add et re-commit
git add -A
git commit -m "..."
```

### Pylint n'est pas à 10/10

```
# Voir les messages
pylint src/forgecode/ --output-format=json2 | jq

# Fixer le fichier coupable
pylint src/forgecode/mon_fichier.py
```

---

## Raccourcis mentaux

| Situation | Commande |
|-----------|----------|
| Je viens de coder un truc | `pytest tests/categorie/ -v` puis `pre-commit run --all-files` |
| Avant de commit | `pre-commit run --all-files` puis `git add -A && git commit` |
| Je veux lancer tout | `pytest && pre-commit run --all-files` |
| Je débugge un agent | `python -m forgecode chat` puis `/auto <prompt>` |
| Je débugge un test E2E | `python test_forgecode_automated.py --test <cat> -v` |
| Je vérifie la VRAM | `watch -n 1 nvidia-smi` |
| Je veux un test rapide | `pytest -x --ignore=tests/e2e` |
