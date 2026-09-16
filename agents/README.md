# ForgeCode — Architecture des Agents

ForgeCode est un orchestrateur d’agents spécialisés pour le développement logiciel assisté par IA.  
Il repose sur une architecture modulaire, propre, extensible et entièrement pilotée par des prompts externalisés.

---

# 🧠 Architecture générale

```
User Input
     ↓
AutonomousAgent
     ↓
PlannerAgent → ArchitectAgent (optionnel)
     ↓
CodingAgent → Tools (read/write/exec)
     ↓
ReviewerAgent
     ↓
ReviewerStrictAgent
     ↓
Final Patch
```

---

# 📦 Structure du projet

```
prompts/
    global/
        forgecode_global.md
        forgecode_style.md
        forgecode_safety.md
        forgecode_coherence.md
    agents/
        architect_agent.md
        planner_agent.md
        coding_agent.md
        debugger_agent.md
        reviewer_agent.md
        reviewer_strict_agent.md
        react_loop.md

agents/
    architect_agent.py
    planner_agent.py
    coding_agent.py
    debugger_agent.py
    reviewer_agent.py
    reviewer_strict_agent.py
    autonomous_agent.py
    react_loop.py
    base_agent.py

core/
    context_manager.py
    prompt_validator.py
```

---

# 🧩 Les agents

## ArchitectAgent
Analyse la structure du projet et propose un plan de refactor multi-fichiers.

## PlannerAgent
Décompose la demande utilisateur en un plan d’actions structuré.

## CodingAgent
Applique les modifications, écrit les fichiers, exécute les commandes.

## DebuggerAgent
Analyse les erreurs, exécute les tests, corrige les problèmes.

## ReviewerAgent
Fait une revue de code classique : lisibilité, robustesse, sécurité.

## ReviewerStrictAgent
Évalue objectivement un patch et produit un score 0–100.

## AutonomousAgent
Boucle jusqu’à obtenir un patch accepté par ReviewerStrictAgent.

## ReActLoop
Implémente la boucle ReAct (Thought → Action → Observation → Reflection).

---

# 🧱 BaseAgent et prompts globaux

Chaque agent hérite de `BaseAgent`, qui injecte automatiquement :

- Prompt global ForgeCode  
- Prompt de style  
- Prompt de sécurité  
- Prompt de cohérence  
- Prompt spécifique à l’agent  
- Prompt dynamique (variables)  

---

# 🧪 Validation automatique des prompts

Le fichier `core/prompt_validator.py` vérifie :

- Variables manquantes  
- Blocs `[KEY]` invalides  
- Fichiers manquants  
- Placeholders orphelins  

---

# 🛠️ Outils (Tools)

Les agents peuvent utiliser :

- read_file  
- write_file  
- run_command  
- search  
- etc.

---

# 🧬 ReActLoop

Tous les agents (sauf AutonomousAgent) utilisent ReAct :

```
Thought:
Action:
ActionInput:
Observation:
Reflection:
```

---

# 🏁 Conclusion

ForgeCode est une architecture d’agents IA :

- robuste  
- modulaire  
- entièrement pilotée par des prompts  
- extensible  
- professionnelle  

