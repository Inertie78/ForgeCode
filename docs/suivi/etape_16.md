# Prompt — Bloc 16 : Plugin Ecosystem Avancé

Tu es un architecte logiciel expert en écosystèmes extensibles type IDE moderne.

Ta mission est de transformer ForgeCode en plateforme extensible via plugins.

---

# Architecture

```text
plugins/
├── core/
├── loader/
├── registry/
├── discovery/
├── sandbox/
├── manifests/
└── examples/
```

---

# Objectif

Créer un système de plugins capable de :

- ajouter des tools
- ajouter des agents
- ajouter des prompts
- ajouter des workflows
- ajouter des modèles LLM
- étendre la CLI et la TUI

---

# Plugin Lifecycle

Créer un cycle complet :

```text
discover → validate → load → register → activate → runtime → unload
```

---

# Plugin Base

Créer :

```python
class Plugin:
    pass
```

Fonctionnalités :

- metadata
- hooks
- permissions
- dependencies
- isolation

---

# Plugin Loader

Créer :

```python
class PluginLoader:
    pass
```

Fonctionnalités :

- auto-discovery
- hot reload
- dependency resolution
- versioning
- validation schema

---

# Registry Avancé

Créer registry global :

- tools
- agents
- prompts
- models
- UI components
- workflows

---

# Plugin Manifest

Standardiser :

```json
{
  "name": "string",
  "version": "semver",
  "description": "string",
  "entrypoint": "module.path",
  "permissions": {
    "filesystem": true,
    "shell": false,
    "network": false
  },
  "dependencies": []
}
```

---

# Sandbox Plugins

Isoler plugins :

- permissions strictes
- sandbox runtime
- limitation filesystem
- limitation shell
- isolation process

---

# Hooks système

Créer hooks globaux :

```python
on_load()
on_unload()
on_tool_register()
on_agent_spawn()
on_task_start()
on_task_end()
```

---

# Plugin Examples

Créer plugins exemples :

- file explorer plugin
- git UI plugin
- code formatter plugin
- test runner plugin

---

# Contraintes

Utiliser :

- importlib
- pydantic
- asyncio
- pathlib

---

# Livrables

1. architecture complète
2. plugin system complet
3. loader dynamique
4. registry global
5. sandbox plugins
6. hot reload
7. exemples plugins
8. documentation

---

# Objectif final

ForgeCode doit devenir une plateforme type VSCode mais IA-native.
