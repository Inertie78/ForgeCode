# Bloc 24 — Chantier 2 : Versioning + CHANGELOG + LICENSE

**Statut** : à démarrer (après chantier 1)
**Durée estimée** : 2h30
**Dépendances** : chantier 1

---

## Objectif

Formaliser le versioning (source unique, semver), ajouter un
CHANGELOG structuré et une LICENSE open source.

---

## Décisions actées

| # | Décision |
|---|----------|
| 1 | Version source unique : `src/forgecode/__init__.py` (`__version__`) |
| 2 | Versioning : semver strict (`MAJOR.MINOR.PATCH`) |
| 3 | CHANGELOG : format Keep a Changelog |
| 4 | LICENSE : MIT (à confirmer) |
| 5 | Version courante : `0.8.6` |

---

## Livrables

### Fichiers à créer

**`CHANGELOG.md`**

Format Keep a Changelog :

- Unreleased
- 0.8.6 — v0.8.6-stable (HEAD actuel)
- 0.8.5
- etc. (rétroactif partiel acceptable)

**`LICENSE`**

- MIT (année + auteur à compléter par toi)

### Fichiers à modifier

**`src/forgecode/__init__.py`**

- `__version__ = "0.8.6"` (source unique)
- docstring propre

**`pyproject.toml`**

- `dynamic = ["version"]`
- `[tool.hatch.version]` path = `src/forgecode/__init__.py`

---

## Fichiers dont j'ai besoin (inputs)

1. `src/forgecode/__init__.py`
2. `pyproject.toml` (chantier 1)
3. `docs/ROADMAP.md` (pour l'historique)

---

## Commit cible

```
chore(packaging): add CHANGELOG, LICENSE and single-source version
```

---

## Critères de validation

- [ ] `CHANGELOG.md` créé
- [ ] `LICENSE` créé
- [ ] Version dynamique lue depuis `__init__.py`
- [ ] Pre-commit 7/7

---

## Journal

(vide)
