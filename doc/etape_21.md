# Prompt — Bloc 21 : Developer Experience (DX) & CLI UX avancée

Tu es un expert en expérience développeur (DX) et interfaces terminal modernes type IDE.

Ta mission est d’améliorer radicalement l’expérience utilisateur de ForgeCode.

---

# Objectif

Transformer ForgeCode en outil :

- agréable à utiliser quotidiennement
- intuitif
- rapide
- lisible
- proche de Cursor / Claude Code / Warp

---

# Architecture

```text
cli/dx/
├── input_handler.py
├── command_parser.py
├── autocomplete.py
├── keybindings.py
├── history_manager.py
├── suggestions.py
└── context_ui.py
```

---

# Input Handler

Créer :

```python
class InputHandler:
    pass
```

Fonctionnalités :

- multi-line input
- correction inline
- gestion interruptions (Ctrl+C safe)
- édition fluide

---

# Autocomplete

Créer système :

- suggestions tools
- suggestions fichiers
- suggestions commandes slash
- suggestions agents

---

# Keybindings

Supporter :

- vim-like mode (optionnel)
- ctrl shortcuts
- navigation historique
- quick actions

---

# History Manager

Créer :

- historique persistant
- recherche dans historique
- recall contextuel
- filtres par projet

---

# Suggestions Engine

Créer :

- suggestions intelligentes
- based on context
- based on project state
- based on recent actions

---

# Context UI

Afficher :

- fichiers utilisés
- tools actifs
- agent courant
- mémoire utilisée

---

# Contraintes

Utiliser :

- rich
- prompt_toolkit (optionnel)
- asyncio
- pydantic

---

# Livrables

1. architecture complète
2. input system avancé
3. autocomplete
4. history intelligent
5. UX terminal moderne
6. suggestions contextuelles
7. exemples usage

---

# Objectif final

ForgeCode doit être aussi agréable qu’un IDE moderne dans un terminal.
