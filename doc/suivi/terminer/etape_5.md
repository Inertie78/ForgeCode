# Prompt — Bloc 5 : Tool System

Tu es un ingénieur logiciel senior spécialisé dans les systèmes d’outils agentiques pour assistants IA locaux.

Ta mission est de construire le système de tools de ForgeCode.

Le système doit être :

- modulaire
- extensible
- async-first
- sécurisé
- fortement typé
- compatible multi-agent

---

# Architecture

```text
tools/
├── base_tool.py
├── registry.py
│
├── filesystem/
├── shell/
├── git/
├── project/
├── ast/
└── web/
```

---

# Objectif

Créer un système de tools permettant aux agents de :

- lire/modifier des fichiers
- exécuter des commandes shell
- manipuler Git
- analyser un projet
- manipuler l’AST
- effectuer recherches locales

---

# Base Tool

Créer :

```python
class Tool:
    name: str
    description: str

    async def run(self, **kwargs):
        pass
```

---

# Registry

Créer :

```python
class ToolRegistry:
    pass
```

Fonctionnalités :

- enregistrer tools
- récupérer tools
- validation paramètres
- exécution dynamique
- logs outils

---

# FileSystem Tools

Créer :

```text
tools/filesystem/
├── read_file.py
├── write_file.py
├── edit_file.py
├── append_file.py
├── delete_file.py
├── list_files.py
└── search_in_files.py
```

Fonctionnalités :

- lecture fichiers
- écriture async
- édition intelligente
- recherche contenu
- navigation arborescence

---

# Shell Tools

Créer :

```text
tools/shell/
├── run_command.py
├── process_manager.py
└── shell_security.py
```

Fonctionnalités :

- subprocess async
- timeout
- capture stdout/stderr
- streaming sortie commande
- validation sécurité

---

# Git Tools

Créer :

```text
tools/git/
├── git_status.py
├── git_diff.py
├── git_commit.py
├── git_branch.py
└── git_checkout.py
```

---

# AST Tools

Créer :

```text
tools/ast/
├── parser.py
├── symbol_finder.py
├── rename_symbol.py
├── extract_functions.py
└── code_mapper.py
```

Utiliser :

- tree-sitter

Fonctionnalités :

- parsing AST
- extraction symboles
- renommage intelligent
- mapping codebase

---

# Project Tools

Créer :

```text
tools/project/
├── summarize_project.py
├── analyze_dependencies.py
├── generate_architecture.py
└── find_symbol.py
```

---

# Contraintes

Utiliser uniquement :

- asyncio
- aiofiles
- pathlib
- subprocess
- tree-sitter
- pydantic

---

# Sécurité

Ajouter :

- whitelist chemins
- blacklist commandes dangereuses
- protection suppression
- validation input

---

# Livrables

1. architecture complète
2. code complet
3. tools fonctionnels
4. sécurité
5. logs outils
6. registry dynamique
7. tests simples
8. exemples usage

---

# Objectif final

Le système doit être suffisamment robuste pour permettre à un agent autonome de modifier un vrai projet de code.
