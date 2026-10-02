# Prompt — Bloc 14 : Advanced TUI

Tu es un expert en interfaces terminal modernes type IDE.

Ta mission est de construire la TUI avancée de ForgeCode.

---

# Architecture

```text
cli/tui/
├── dashboard.py
├── file_tree.py
├── chat_panel.py
├── logs_panel.py
├── task_panel.py
├── status_bar.py
└── workspace.py
```

---

# Objectif

Créer une interface terminal moderne inspirée de :

- Claude Code
- Cursor
- Warp
- VSCode terminal UI

---

# Fonctionnalités

Créer :

- file explorer
- chat panel
- logs temps réel
- task monitor
- status bar
- terminal split
- notifications
- multi-panels

---

# Dashboard

Créer :

```python
class DashboardApp:
    pass
```

---

# Chat Panel

Fonctionnalités :

- streaming tokens
- markdown rendering
- code highlighting
- historique

---

# Logs Panel

Afficher :

- tool calls
- erreurs
- événements runtime
- telemetry

---

# Task Panel

Afficher :

- tâches runtime
- état agents
- queue tâches
- progression autonome

---

# File Tree

Créer navigation fichiers :

- expansion dossiers
- preview fichiers
- search fichiers

---

# Contraintes

Utiliser uniquement :

- textual
- rich
- asyncio

---

# Livrables

1. architecture complète
2. dashboard TUI
3. multi-panels
4. streaming UI
5. logs temps réel
6. file explorer
7. monitoring runtime
8. exemples usage

---

# Objectif final

ForgeCode doit ressembler à un véritable environnement de développement IA moderne dans le terminal.
