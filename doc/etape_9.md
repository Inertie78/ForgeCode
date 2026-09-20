# Prompt — Bloc 9 : Prompt System

Tu es un expert en prompt engineering pour agents IA autonomes.

Ta mission est de construire le système de prompts dynamiques de ForgeCode.

---

# Architecture

```text
prompts/
├── coding_agent.txt
├── planner.txt
├── debugger.txt
├── reviewer.txt
├── architect.txt
├── autonomous.txt
└── templates/
```

---

# Objectif

Créer un système permettant :

- prompts spécialisés
- rôles dynamiques
- templates prompts
- injection contexte
- prompt composition

---

# Prompt Manager

Créer :

```python
class PromptManager:
    pass
```

Fonctionnalités :

- charger prompts
- templates dynamiques
- variables runtime
- sélection rôle agent

---

# Prompts spécialisés

Créer prompts pour :

- coding
- planning
- debugging
- review
- architecture
- autonomie

---

# Prompt Templates

Créer système :

```text
{{context}}
{{memory}}
{{tools}}
{{goal}}
```

---

# Prompt Composition

Créer pipeline :

```text
System Prompt
    +
Project Context
    +
Memory
    +
Available Tools
    +
User Goal
```

---

# Contraintes

Utiliser :

- pathlib
- jinja2
- asyncio
- pydantic

---

# Livrables

1. architecture complète
2. prompt manager
3. templates dynamiques
4. prompts spécialisés
5. injection contexte
6. exemples prompts
7. composition pipeline
8. tests simples

---

# Objectif final

Le système doit permettre aux agents de changer intelligemment de comportement selon les tâches.
