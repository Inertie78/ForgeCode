# Bloc 15 — Tests & Quality

**Statut** : à démarrer
**Objectif** : consolider l'infrastructure de tests et qualité
**Durée estimée** : 15h (4 chantiers)
**Dépendances** : blocs 1–10

---

## Contexte

ForgeCode a déjà :

- 2642 tests verts
- Pylint 10/10
- Pyright 0
- Xenon 0 bloc C
- Pre-commit 7/7

Il manque :

- tests E2E (CLI → orchestrateur → workspace réel)
- CI (GitHub Actions)
- coverage report
- bench de régression (temps d'exécution)
- documentation de la stratégie de test

Ce bloc **ne réécrit aucun test existant**. Il ajoute ce qui
manque et met en place la mesure.

---

## Décisions actées

| # | Décision | Raison |
|---|----------|--------|
| 1 | Coverage : `pytest-cov` avec seuil 80% | Cible réaliste |
| 2 | CI : GitHub Actions | Standard open source |
| 3 | E2E : 5 scénarios prioritaires | Valeur > exhaustivité |
| 4 | Bench régression : temps des 2642 tests | Détection de régression de perf |
| 5 | Pas de mutation testing (hors scope) | Complexité inutile pour v1 |
| 6 | `Makefile` pour les commandes répétées | DX |

---

## Architecture cible

```
tests/
├── unit/           # existant
├── integration/    # existant partiel
├── e2e/            # à étoffer
├── fixtures/       # à structurer
├── mocks/          # à structurer
└── benchmarks/     # à structurer

.github/
└── workflows/
    ├── tests.yml       # NOUVEAU
    ├── lint.yml        # NOUVEAU
    └── quality.yml     # NOUVEAU

scripts/
├── bench_tests.py      # NOUVEAU
└── coverage.sh         # NOUVEAU

Makefile                 # NOUVEAU
docs/TESTING.md          # NOUVEAU
```

---

## Les 4 chantiers

| # | Chantier | Livrables | Durée |
|---|----------|-----------|-------|
| 1 | E2E scenarios | `tests/e2e/`, fixtures | 4h |
| 2 | Coverage + bench régression | `scripts/`, `pyproject.toml` | 3h |
| 3 | CI GitHub Actions | `.github/workflows/` | 4h |
| 4 | Makefile + TESTING.md | `Makefile`, `docs/TESTING.md` | 4h |

Ordre validé : 1 → 2 → 3 → 4.

---

## Contraintes

- Rétrocompatibilité stricte
- Pre-commit 7/7 à chaque commit
- Fichier > 500 LOC interdit
- Xenon : 0 bloc C
- Un chantier = un commit atomique

---

## Journal

Voir `journal.md`.
