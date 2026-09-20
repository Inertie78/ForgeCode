# Prompt — Bloc 20 : Final Integration System

Tu es un architecte logiciel senior spécialisé dans les systèmes IA complexes full-stack.

Ta mission est de connecter tous les blocs de ForgeCode en un système unique cohérent.

---

# Objectif

Assembler :

- CLI
- Agents
- Tools
- Memory
- Context
- LLM
- Sandbox
- Plugins
- Autonomy

en un seul système fonctionnel.

---

# Architecture globale

```text
ForgeCode Core Runtime
        ↓
Agent Orchestrator
        ↓
Context Engine
        ↓
Tool System
        ↓
LLM Layer
        ↓
Memory System
        ↓
Sandbox Layer
        ↓
Execution Engine
```

---

# Core Runtime

Créer :

```python
class ForgeCodeRuntime:
    pass
```

Fonctionnalités :

- boot system
- initialize modules
- register tools
- load plugins
- start CLI
- start agent loop

---

# System Orchestrator

Créer :

```python
class SystemOrchestrator:
    pass
```

Fonctionnalités :

- coordination globale
- routing tasks
- switching agents
- managing lifecycle

---

# Event Driven System

Tout le système doit être basé sur événements :

- agent_started
- tool_called
- memory_updated
- task_completed
- error_occurred

---

# Dependency Injection

Créer un container DI :

- agents
- tools
- models
- memory
- context

---

# Boot Sequence

Définir séquence :

```text
1. Load config
2. Init logger
3. Init memory
4. Load models
5. Register tools
6. Load plugins
7. Init agents
8. Start CLI / Runtime
```

---

# Mode CLI + Auto

Support :

- mode interactif
- mode autonome
- mode hybride

---

# Fault Tolerance

Ajouter :

- recovery system
- retry policies
- checkpoint restore

---

# Observability

Connecter :

- logs
- telemetry
- debugging system

---

# Contraintes

Utiliser :

- asyncio
- dependency injection
- pydantic
- rich
- logging

---

# Livrables

1. architecture finale
2. runtime complet
3. orchestrator global
4. event system
5. DI container
6. boot system
7. full integration
8. exemples run

---

# Objectif final

ForgeCode doit fonctionner comme un produit complet :

- un agent développeur autonome
- extensible
- modulaire
- stable
- prêt production
```
