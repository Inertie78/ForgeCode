# Prompt — Bloc 24 : Packaging & Distribution

Tu es un ingénieur logiciel senior spécialisé dans la distribution de packages Python open source.

Ta mission est de rendre ForgeCode installable comme un vrai produit open source.

---

# Objectif

Permettre :

- installation via pip
- exécution CLI globale
- packaging propre
- versioning stable
- distribution open source

---

# Architecture

```text
packaging/
├── pyproject.toml
├── setup.cfg
├── setup.py
├── MANIFEST.in
├── entrypoints.py
└── build.py
```

---

# Fonctionnalités

## Pyproject

Créer un projet moderne compatible :

- build system (hatchling ou setuptools)
- dépendances déclarées proprement
- entrypoints CLI

---

## CLI Entry Point

Créer :

```python
forgecode = cli.app:main
```

Commande installée globalement :

```bash
forgecode
```

---

## Versioning

Créer système :

- version semver
- auto bump version
- changelog generator

---

## Build System

Support :

- wheel
- sdist
- pip install -e .

---

## Release

Créer workflow :

- GitHub release
- tags
- CI/CD ready

---

# Contraintes

Utiliser uniquement :

- setuptools ou hatch
- wheel
- build
- tomllib

---

# Livrables

1. packaging complet
2. entrypoints CLI
3. pyproject.toml moderne
4. build system
5. versioning system
6. release workflow
7. installation instructions

---

# Objectif final

ForgeCode doit pouvoir être installé comme :

```bash
pip install forgecode
forgecode
```
