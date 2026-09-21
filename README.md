# ForgeCode — Agent Engine

ForgeCode est un moteur agentique autonome basé sur une architecture multi‑agent
et une boucle ReAct avancée.

---

# 🚀 Architecture

```
agents/
├── base_agent.py
├── coding_agent.py
├── planner_agent.py
├── debugger_agent.py
├── reviewer_agent.py
├── orchestrator/
│   ├── base.py
│   ├── executor.py
│   ├── planner_flow.py
│   ├── step_dispatcher.py
│   ├── handlers/
│   │   ├── review.py
│   │   └── test.py
│   └── patch_pipeline.py
└── react/
    ├── react_loop.py
    ├── parser.py
    ├── step_executor.py
    └── templates/
```

---

# 🧠 Boucle ReAct

ForgeCode implémente une boucle ReAct complète :

```
while not done:
    Thought
    Action
    ActionInput
    Observation
    Reflection
```

Cette boucle est utilisée par le **CodingAgent**, qui :

- réfléchit
- choisit un outil
- exécute
- observe
- corrige
- continue jusqu’à résolution

---

# 🤖 Agents spécialisés

## PlannerAgent
Génère un plan structuré (JSON) pour résoudre la tâche.

## CodingAgent
Implémente la boucle ReAct pour écrire ou modifier du code.

## ReviewerAgent
Analyse un patch et renvoie :

```json
{
  "approve": true | false,
  "issues": [...]
}
```

## DebuggerAgent
Analyse les erreurs d’exécution ou de tests :

```json
{
  "fix_required": true | false,
  "suggested_fix": "..."
}
```

---

# 🧩 Orchestrateur

L’orchestrateur coordonne tous les agents :

```
Planner → Coding → Reviewer → (Approve / Reject)
Reject → Debugger → Nouveau plan → ...
```

Il gère :

- le routing des tâches
- l’exécution des plans
- les outils
- les métadonnées
- les backups et rollbacks
- la boucle de correction automatique

---

# 🔁 Boucle autonome

ForgeCode inclut une boucle autonome :

```
AutonomousLoop
    → handle_with_meta()
    → analyse review_result
    → analyse debug_result
    → relance un plan si nécessaire
```

Elle permet au système de converger automatiquement vers une solution.

---

# 🧪 Exemple d’usage

```python
orch = AgentOrchestrator()
ctx = ContextFactory("workspace").create("Corrige la fonction foo()")

result, meta = await orch.handle_with_meta(ctx)
print(result)
```

---

# 📦 Fonctionnalités clés

- Multi‑agent
- ReAct Loop
- Debugging automatique
- Review automatique
- Patch pipeline avec diff + rollback
- Logs agentiques détaillés
- Boucle autonome multi‑itérations

---

# 🏁 Objectif

Fournir un moteur agentique complet, robuste et extensible,
capable de résoudre des tâches complexes de développement logiciel.

### CUDA runtime pour llama-cpp-python

Le venv est configuré pour utiliser CUDA 13.4 via `LD_LIBRARY_PATH`
(dans `.venv/bin/activate`).

Si tu recrées le venv, ajoute :

    export LD_LIBRARY_PATH=/usr/local/cuda-13.4/lib64:$LD_LIBRARY_PATH
