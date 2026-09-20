# Prompt — Bloc 25 : Configuration & Profiles avancés

Tu es un expert en systèmes de configuration complexes pour applications IA.

Ta mission est de créer un système de configuration avancé pour ForgeCode.

---

# Objectif

Permettre :

- configuration multi-environnements
- override par projet
- profils utilisateur
- configuration dynamique runtime

---

# Architecture

```text
core/config/
├── settings.py
├── profiles.py
├── loader.py
├── validator.py
└── resolver.py
```

---

# Fonctionnalités

## Settings System

Créer :

```python
class Settings(BaseSettings):
    pass
```

---

## Profiles

Support :

- dev
- production
- local
- debug
- autonomous mode

---

## Hierarchy

Ordre priorité :

1. CLI arguments
2. env variables
3. project config (.forgecode/)
4. global config
5. defaults

---

## Project Config

Créer fichier :

```text
.forgecode/config.yaml
```

---

## Runtime Overrides

Permettre modification config sans restart.

---

## Validation

- Pydantic validation
- schema strict

---

# Contraintes

Utiliser :

- pydantic
- yaml
- dotenv
- pathlib

---

# Livrables

1. architecture complète
2. config system
3. profiles system
4. hierarchy resolver
5. runtime overrides
6. validation schema
7. exemples usage

---

# Objectif final

ForgeCode doit être configurable comme un vrai produit enterprise.
