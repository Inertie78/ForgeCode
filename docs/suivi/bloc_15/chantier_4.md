# Bloc 15 — Chantier 4 : Makefile + TESTING.md

**Statut** : à démarrer (après chantier 3)
**Durée estimée** : 4h
**Dépendances** : chantiers 1, 2, 3

---

## Objectif

Ajouter un `Makefile` pour les commandes répétées, documenter la
stratégie de test dans `docs/TESTING.md`, clore le bloc 15.

---

## Décisions actées

| # | Décision |
|---|----------|
| 1 | `Makefile` : cibles simples, pas de magic |
| 2 | Cibles : `test`, `test-fast`, `test-e2e`, `lint`, `format`, `coverage`, `bench`, `check`, `clean` |
| 3 | `docs/TESTING.md` couvre structure + conventions + CI |
| 4 | `docs/ROADMAP.md` mis à jour |

---

## Livrables

### Fichiers à créer

**`Makefile`**

Cibles :

- `test` : `pytest`
- `test-fast` : `pytest -x --ignore=tests/e2e`
- `test-e2e` : `pytest tests/e2e`
- `lint` : `pylint`, `pyright`, `xenon`
- `format` : `ruff`, `black`
- `coverage` : `bash scripts/coverage.sh`
- `bench` : `python scripts/bench_tests.py`
- `check` : `lint + test`
- `clean` : nettoie `__pycache__`, `.pytest_cache`, `.coverage`, `htmlcov`

**`docs/TESTING.md`**

Sections :

1. Vue d'ensemble
2. Structure des tests (unit / integration / e2e / benchmarks)
3. Conventions (nommage, fixtures, mocks)
4. Fixtures partagées (`conftest.py`)
5. Coverage : cible, mesure, rapport
6. Bench régression : usage
7. CI : workflows et déclencheurs
8. Commandes utiles (Makefile)
9. Limites et pistes futures

### Fichiers à modifier

**`docs/ROADMAP.md`**

- passer bloc 15 en terminé

**`docs/suivi/bloc_15/README.md`**

- passer bloc en terminé

---

## Fichiers dont j'ai besoin (inputs)

1. `pyproject.toml`
2. `.pre-commit-config.yaml`
3. `docs/ROADMAP.md`
4. `scripts/coverage.sh` (chantier 2)
5. `scripts/bench_tests.py` (chantier 2)

---

## Commit cible

```
chore(quality): add Makefile + TESTING.md, close bloc 15
```

---

## Critères de validation

- [ ] `Makefile` fonctionnel
- [ ] `docs/TESTING.md` complet
- [ ] `docs/ROADMAP.md` mis à jour
- [ ] Pre-commit 7/7

---

## Journal

(vide)
