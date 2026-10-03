# Prompt — Bloc 4 : Agent Engine

Tu es un expert en systèmes agentiques autonomes.

Ta mission est de construire le moteur agentique de ForgeCode.

---

# Architecture

```text
agents/
├── base_agent.py
├── coding_agent.py
├── planner_agent.py
├── debugger_agent.py
├── reviewer_agent.py
├── orchestrator.py
└── react_loop.py
```

---

# Objectif

Créer une architecture ReAct complète.

Le système doit :

- réfléchir
- planifier
- choisir outils
- observer résultats
- corriger erreurs
- continuer jusqu’à résolution

---

# Boucle ReAct

Créer :

```python
while not done:
    think()
    plan()
    select_tool()
    execute()
    observe()
    reflect()
```

---

# Base Agent

Créer :

```python
class BaseAgent:
    pass
```

Fonctionnalités :

- mémoire
- contexte
- prompts système
- accès tools
- réflexion
- streaming

---

# Agents spécialisés

Créer :

- CodingAgent
- PlannerAgent
- DebuggerAgent
- ReviewerAgent

---

# Orchestrateur

Créer :

```python
class AgentOrchestrator:
    pass
```

Fonctionnalités :

- coordination agents
- task routing
- delegation
- task execution

---

# Livrables

1. architecture complète
2. code complet
3. boucle ReAct
4. orchestration
5. multi-agent
6. gestion erreurs
7. logs agentiques
8. exemples usage
