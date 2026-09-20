# Prompt — Bloc 11 : Plugin System

Tu es un architecte logiciel expert en systèmes plugins modulaires.

Ta mission est de construire le système plugins de ForgeCode.

Le système doit permettre d’ajouter dynamiquement :

- tools
- agents
- prompts
- workflows
- providers modèles

sans modifier le cœur du projet.

---

# Architecture

```text
plugins/
├── loader.py
├── plugin_base.py
├── registry.py
├── discovery.py
└── manifests/
```

---

# Objectif

Créer une architecture plugins moderne inspirée de :

- VSCode
- Obsidian
- JetBrains
- Cursor

---

# Plugin Base

Créer :

```python
class Plugin:
    pass
```

Fonctionnalités :

- metadata
- lifecycle hooks
- registration
- activation/désactivation

---

# Plugin Loader

Créer :

```python
class PluginLoader:
    pass
```

Fonctionnalités :

- découverte plugins
- chargement dynamique
- hot reload
- validation plugins

---

# Plugin Manifest

Créer format manifest :

```json
{
  "name": "example_plugin",
  "version": "1.0.0",
  "author": "ForgeCode",
  "tools": [],
  "agents": []
}
```

---

# Registry

Créer registry plugins :

- tools
- agents
- prompts
- workflows

---

# Hooks

Supporter hooks :

```python
on_load()
on_unload()
on_agent_start()
on_tool_execute()
on_project_open()
```

---

# Sécurité plugins

Ajouter :

- validation plugins
- isolation logique
- permissions plugins
- sandbox plugins

---

# Contraintes

Utiliser :

- importlib
- pathlib
- pydantic
- asyncio

---

# Livrables

1. architecture complète
2. plugin loader
3. registry
4. lifecycle hooks
5. manifests
6. hot reload
7. exemples plugins
8. sécurité plugins

---

# Objectif final

ForgeCode doit devenir extensible comme un véritable IDE moderne.
