# Prompt — Bloc 13 : Autonomous Runtime

Tu es un expert en agents autonomes et systèmes distribués.

Ta mission est de construire le runtime autonome de ForgeCode.

---

# Architecture

```text
core/runtime/
├── autonomous_loop.py
├── task_queue.py
├── execution_graph.py
├── checkpoint_manager.py
├── recovery.py
└── scheduler.py
```

---

# Objectif

Créer un système capable :

- d’exécuter des tâches longues
- d’enchaîner actions
- de survivre aux crashes
- de reprendre exécution
- de planifier étapes

---

# Autonomous Loop

Créer :

```python
class AutonomousRuntime:
    pass
```

Fonctionnalités :

- task execution
- planning
- retries
- observation
- self-correction

---

# Task Queue

Créer queue tâches :

```python
class TaskQueue:
    pass
```

Fonctionnalités :

- FIFO queue
- priorité
- persistence
- retries

---

# Execution Graph

Créer graphe exécution :

- étapes
- dépendances
- état tâches
- historique runtime

---

# Checkpoints

Créer système checkpoints :

- sauvegarde état
- restauration runtime
- reprise après crash

---

# Recovery

Créer système recovery :

- récupération erreurs
- rollback logique
- redémarrage runtime

---

# Scheduler

Créer scheduler :

- tâches planifiées
- background jobs
- loops autonomes

---

# Contraintes

Utiliser :

- asyncio
- sqlite3
- pathlib
- pydantic

---

# Livrables

1. architecture complète
2. autonomous runtime
3. task queue
4. checkpoints
5. recovery system
6. execution graph
7. scheduler
8. exemples usage

---

# Objectif final

ForgeCode doit pouvoir fonctionner comme un véritable agent autonome longue durée.
