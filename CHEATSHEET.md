# ForgeCode — Cheatsheet

Commandes utiles au quotidien. À garder sous la main.

---

## Tests

`/`/`bash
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
`/`/`

---

## Qualité

`/`/`bash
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
`/`/`

---

## Chat interactif

`/`/`bash
# Lancer le chat (mode interactif)
python -m forgecode chat

# Lancer en mode autonome
python -m forgecode chat --auto

# Ou via l'entry point (si installé)
forgecode chat
`/`/`

### Slash commands

`/`/`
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
`/`/`

---

## Modèles

`/`/`bash
# Lister les modèles Ollama
ollama list

# Charger un modèle Ollama
ollama pull llama3.1:8b
ollama pull qwen2.5-coder:7b

# Tester un modèle en direct
ollama run llama3.1:8b "Dis bonjour"

# Vérifier la VRAM utilisée
nvidia-smi

# Surveiller la VRAM en continu
watch -n 1 nvidia-smi
`/`/`

---

## Benchmarks

`/`/`bash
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
`/`/`

---

## Configuration

`/`/`bash
# Voir la config active
python -m forgecode config

# Config au format JSON
python -m forgecode config --json

# Fichiers de config
cat config/forgecode.models.json     # modèles (à créer si absent)
cat config/settings.json              # runtime
cat .env.dev                          # env dev
`/`/`

---

## Git (workflow projet)

`/`/`bash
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
`/`/`

### Convention de commit

`/`/`
feat(scope): nouvelle fonctionnalité
fix(scope): correction de bug
docs(scope): documentation
chore(scope): tâche de maintenance
test(scope): ajout de tests
refactor(scope): refactoring sans changement de comportement
ci: configuration CI
`/`/`

Scopes courants : `context`, `agents`, `tools`, `memory`, `bench`, `cli`, `docs`, `lint`.

---

## Dépannage

### Un test E2E échoue

`/`/`bash
# Reproduire en isolé avec verbose
python test_forgecode_automated.py --test filesystem -v

# Regarder le rapport JSON
cat workspace/test_report.json | jq '.failed_tests'

# Vérifier la VRAM pendant l'exécution
watch -n 1 nvidia-smi
`/`/`

### Un modèle ne se charge pas

`/`/`bash
# Vérifier Ollama
systemctl status ollama
ollama list

# Vérifier la VRAM
nvidia-smi

# Forcer le déchargement d'Ollama
curl http://localhost:11434/api/generate \
     -d '{"model": "llama3.1:8b", "keep_alive": 0}'
`/`/`

### Pre-commit échoue

`/`/`bash
# Voir les hooks qui échouent
pre-commit run --all-files --verbose

# Le hook a corrigé un fichier → re-add et re-commit
git add -A
git commit -m "..."
`/`/`

### Pylint n'est pas à 10/10

`/`/`bash
# Voir les messages
pylint src/forgecode/ --output-format=json2 | jq

# Fixer le fichier coupable
pylint src/forgecode/mon_fichier.py
`/`/`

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
