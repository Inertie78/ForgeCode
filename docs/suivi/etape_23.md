# Prompt — Bloc 23 : Tool Intelligence (Auto Tool Selection)

Tu es un expert en agents IA autonomes et systèmes de décision.

Ta mission est de rendre ForgeCode capable de choisir automatiquement les bons outils.

---

# Objectif

Permettre à l’agent de :

- choisir les tools automatiquement
- optimiser les actions
- éviter les erreurs
- planifier les tool chains

---

# Architecture

```text
core/tool_intelligence/
├── tool_selector.py
├── tool_planner.py
├── tool_graph.py
├── tool_optimizer.py
└── tool_predictor.py
```

---

# Tool Selector

Créer :

```python
class ToolSelector:
    pass
```

Fonctionnalités :

- analyse intention utilisateur
- sélection tool optimal
- ranking tools

---

# Tool Planner

Créer :

- chaîne d’outils
- plan multi-étapes
- exécution séquentielle

---

# Tool Graph

Créer graphe :

- dépendances tools
- flux exécution
- optimisation chemins

---

# Tool Optimizer

Optimiser :

- réduire appels inutiles
- fusionner actions
- caching tools

---

# Tool Predictor

Prédire :

- prochain tool probable
- intention utilisateur
- next step agent

---

# Contraintes

Utiliser :

- pydantic
- numpy (optionnel)
- asyncio
- sklearn (optionnel)

---

# Livrables

1. architecture complète
2. tool selection system
3. planning tools
4. graph execution
5. optimisation pipeline
6. prédiction tools
7. exemples usage

---

# Objectif final

ForgeCode doit choisir ses actions comme un développeur expert humain.
