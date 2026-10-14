# Bloc 24 — Packaging & Distribution

**Statut** : à démarrer
**Objectif** : rendre ForgeCode installable comme un vrai produit
**Durée estimée** : 8h (3 chantiers)
**Dépendances** : blocs 1–15

---

## Contexte

ForgeCode est aujourd'hui un projet qui s'exécute depuis son
répertoire source avec `.venv`. Pour devenir un vrai produit open
source, il faut :

- un `pyproject.toml` propre et complet
- un entrypoint CLI global (`forgecode`)
- un système de versioning et un CHANGELOG
- un build wheel + sdist reproductible
- des instructions d'installation

Ce bloc ne touche pas au code fonctionnel. Il packagise l'existant.

---

## Décisions actées

| # | Décision | Raison |
|---|----------|--------|
| 1 | Build backend : `hatchling` (moderne, rapide) | Remplace setuptools |
| 2 | Versioning : source unique dans `src/forgecode/__init__.py` | `__version__` |
| 3 | Entry point : `forgecode = forgecode.cli.app:main` | Déjà présent |
| 4 | Extras : `[semantic]`, `[memory]`, `[ranking]`, `[dev]`, `[all]` | Granularité |
| 5 | Publication PyPI : pas en v1 (optionnel) | Hors scope |
| 6 | Licence : à trancher (MIT probable) | Standard open source |

---

## Architecture cible

```
pyproject.toml           # réécrit, propre
MANIFEST.in              # NOUVEAU
CHANGELOG.md             # NOUVEAU
LICENSE                  # NOUVEAU
src/forgecode/
├── __init__.py          # __version__ = "0.8.6"
├── __main__.py          # existant
└── cli/app.py           # existant (entry point)
```

---

## Les 3 chantiers

| # | Chantier | Livrables | Durée |
|---|----------|-----------|-------|
| 1 | pyproject.toml propre | `pyproject.toml`, `MANIFEST.in` | 3h |
| 2 | Versioning + CHANGELOG + LICENSE | `CHANGELOG.md`, `LICENSE`, `__init__.py` | 2h30 |
| 3 | Build + doc installation | `docs/INSTALL.md`, test build | 2h30 |

Ordre validé : 1 → 2 → 3.

---

## Contraintes

- Rétrocompatibilité stricte (le code continue de fonctionner en dev)
- Pre-commit 7/7 à chaque commit
- Un chantier = un commit atomique

---

## Journal

Voir `journal.md`.
