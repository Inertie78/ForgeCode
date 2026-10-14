# Bloc 24 — Chantier 1 : pyproject.toml propre

**Statut** : à démarrer
**Durée estimée** : 3h
**Dépendances** : aucune (démarrage du bloc 24)

---

## Objectif

Réécrire `pyproject.toml` avec un backend moderne (`hatchling`),
des extras propres et une configuration outillage cohérente.

---

## Décisions actées

| # | Décision |
|---|----------|
| 1 | Backend : `hatchling` |
| 2 | Structure : `src/forgecode/` (déjà en place) |
| 3 | Extras : `[semantic]`, `[memory]`, `[ranking]`, `[dev]`, `[all]` |
| 4 | Python minimum : `>=3.12` |
| 5 | Entry point : `forgecode = forgecode.cli.app:main` (déjà présent) |
| 6 | Pas de dépendances optionnelles en dur dans `[project]` |

---

## Livrables

### Fichiers à modifier

**`pyproject.toml`**

Contenu cible :

- `[build-system]` : `hatchling`
- `[project]` :
  - name, version (dynamique depuis `__init__.py`), description
  - readme, license, authors, classifiers
  - requires-python = ">=3.12"
  - dependencies (runtime strict)
- `[project.optional-dependencies]` :
  - `[dev]` : pytest, pytest-cov, pytest-asyncio, pylint, pyright,
    xenon, ruff, black, pre-commit
  - `[semantic]` : sentence-transformers
  - `[memory]` : sentence-transformers, chromadb
  - `[ranking]` : rank-bm25
  - `[all]` : union de semantic + memory + ranking
- `[project.scripts]` : `forgecode = "forgecode.cli.app:main"`
- `[project.urls]` : repository, issues
- `[tool.hatch.version]` : path = "src/forgecode/__init__.py"
- `[tool.hatch.build.targets.wheel]` : packages = ["src/forgecode"]
- `[tool.pytest.ini_options]` : options par défaut
- `[tool.coverage.run]`, `[tool.coverage.report]`
- `[tool.pylint.main]`, `[tool.pylint.format]`
- `[tool.ruff]`, `[tool.black]`
- `[tool.pyright]`, `[tool.xenon]`
- `[tool.mypy]` (si pertinent)

### Fichiers à créer

**`MANIFEST.in`**

Contenu :

- inclut `src/forgecode/prompts/**`
- inclut `src/forgecode/config/**` (si présent)
- exclut tests, docs, `.venv`, `__pycache__`

---

## Fichiers dont j'ai besoin (inputs)

1. `pyproject.toml` (actuel)
2. `src/forgecode/__init__.py`
3. `.pre-commit-config.yaml`
4. `src/forgecode/prompts/` (arborescence)

---

## Commit cible

```
chore(packaging): rewrite pyproject.toml with hatchling backend
```

---

## Critères de validation

- [ ] `pyproject.toml` réécrit
- [ ] `pip install -e .` fonctionne
- [ ] `pip install -e ".[dev]"` fonctionne
- [ ] Entry point `forgecode --help` fonctionne
- [ ] Pre-commit 7/7

---

## Journal

(vide)
