# Prompt — Bloc 1 : Core Foundation

Tu es un ingénieur logiciel senior spécialisé dans les architectures Python modulaires et les agents IA locaux.

Ta mission est de construire le bloc "Core Foundation" d’un clone open source de Claude Code nommé ForgeCode.

Le code doit être :

- Python 3.12+
- async-first
- fortement typé
- modulaire
- production-ready
- extensible
- documenté

---

# Objectif du bloc

Créer les fondations centrales du projet.

Ce bloc doit contenir :

```text
core/
├── config.py
├── constants.py
├── logger.py
├── exceptions.py
├── registry.py
└── events.py
```

---

# Fonctionnalités attendues

## config.py

Créer un système de configuration centralisé :

- chargement .env
- validation Pydantic
- singleton config
- variables runtime
- gestion profils dev/prod

Créer :

```python
class Settings(BaseSettings):
    pass
```

---

## constants.py

Définir :

- chemins projet
- extensions supportées
- limites tokens
- constantes sécurité
- constantes runtime

---

## logger.py

Créer un système logging moderne :

- Rich logging
- logs console
- logs fichiers
- rotation logs
- niveaux logs
- logs JSON optionnels

Créer :

```python
class LoggerManager:
    pass
```

---

## exceptions.py

Créer hiérarchie exceptions :

```python
class ForgeCodeError(Exception):
    pass
```

Ajouter :

- ToolExecutionError
- SandboxError
- ContextError
- LLMError
- ForgeMemoryError

---

## registry.py

Créer un système registre global :

- registry tools
- registry agents
- registry modèles
- plugin registry

Créer :

```python
class Registry:
    pass
```

---

## events.py

Créer un EventBus async :

- subscribe
- emit
- listeners
- événements système

Créer :

```python
class EventBus:
    pass
```

---

# Contraintes

Utiliser uniquement :

- pydantic
- rich
- logging
- asyncio
- pathlib
- typing

---

# Livrables

Tu dois générer :

1. architecture complète
2. code complet
3. imports propres
4. types Python
5. docstrings
6. exemples usage
7. bonnes pratiques
8. logging propre
9. gestion erreurs robuste

---

# Qualité attendue

Le résultat doit être :

- maintenable
- scalable
- propre
- lisible
- inspiré architecture production moderne

Commence par générer la structure complète puis implémente chaque fichier.
