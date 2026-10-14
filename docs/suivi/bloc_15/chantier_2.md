# Bloc 15 — Chantier 2 : Coverage + bench régression

**Statut** : à démarrer (après chantier 1)
**Durée estimée** : 3h
**Dépendances** : chantier 1

---

## Objectif

Ajouter la mesure de coverage (`pytest-cov`) et un bench de
régression qui mesure le temps d'exécution des 2642 tests.

---

## Décisions actées

| # | Décision |
|---|----------|
| 1 | `pytest-cov` avec seuil 80% |
| 2 | Seuil non bloquant au début (`fail_under=0`), à durcir |
| 3 | Bench : script Python qui lance pytest et mesure le temps |
| 4 | Historique : JSON dans `scripts/bench_history.json` |
| 5 | Alerte régression : +20% de temps vs baseline |

---

## Livrables

### Fichiers à créer

**`scripts/bench_tests.py`**

Contenu :

- lance `pytest --durations=20`
- mesure le temps total
- lit/écrit `scripts/bench_history.json`
- affiche un delta vs dernière mesure
- retourne 0 si OK, 1 si régression > 20%

**`scripts/coverage.sh`**

Contenu :

- lance `pytest --cov=forgecode --cov-report=term-missing
  --cov-report=html`
- ouvre (optionnel) le rapport HTML

**`tests/benchmarks/test_regression.py`** (optionnel)

- un test pytest qui mesure le temps d'un sous-ensemble
- échoue si trop lent

### Fichiers à modifier

**`pyproject.toml`**

- ajouter `pytest-cov` dans `[project.optional-dependencies].dev`
- config `[tool.coverage.run]` et `[tool.coverage.report]`
- config `[tool.pytest.ini_options]` pour les options cov par défaut

---

## Fichiers dont j'ai besoin (inputs)

1. `pyproject.toml`
2. `tests/conftest.py`

---

## Commit cible

```
chore(quality): add coverage and test-time regression tracking
```

---

## Critères de validation

- [ ] Coverage mesurée, rapport HTML généré
- [ ] Bench régression fonctionnel
- [ ] Historique JSON créé
- [ ] Pre-commit 7/7

---

## Journal

(vide)
