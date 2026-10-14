# Bloc 15 — Chantier 3 : CI GitHub Actions

**Statut** : à démarrer (après chantier 2)
**Durée estimée** : 4h
**Dépendances** : chantiers 1, 2

---

## Objectif

Mettre en place la CI GitHub Actions : tests, lint, quality gate.

---

## Décisions actées

| # | Décision |
|---|----------|
| 1 | 3 workflows séparés : tests, lint, quality |
| 2 | Python 3.12 uniquement (pas de matrice) |
| 3 | Cache pip pour accélérer |
| 4 | Pas de déploiement automatique (bloc 24 s'en charge) |
| 5 | Pas de dépendances GPU (tests sans modèle réel) |

---

## Livrables

### Fichiers à créer

**`.github/workflows/tests.yml`**

- déclencheur : push + PR
- étapes : setup Python 3.12, install dev, pytest
- cache pip

**`.github/workflows/lint.yml`**

- déclencheur : push + PR
- étapes : ruff, black --check, mypy ou pyright
- cache pip

**`.github/workflows/quality.yml`**

- déclencheur : push sur master
- étapes : pylint, xenon, coverage (upload artifact)

**`.github/workflows/README.md`** (optionnel)

- doc courte des workflows

---

## Fichiers dont j'ai besoin (inputs)

1. `pyproject.toml`
2. `.pre-commit-config.yaml`

---

## Commit cible

```
ci: add tests, lint and quality GitHub Actions workflows
```

---

## Critères de validation

- [ ] 3 workflows créés
- [ ] YAML valide
- [ ] Testés sur une branche temporaire si possible
- [ ] Pre-commit 7/7

---

## Journal

(vide)
