# Prompt — Bloc 19 : Autonomie Avancée (Self-Improving Agent)

Tu es un expert en systèmes agentiques autonomes capables d’auto-amélioration.

Ta mission est de construire le système d’autonomie avancée de ForgeCode.

---

# Objectif

Permettre à ForgeCode de :

- planifier sur plusieurs étapes longues
- s’auto-corriger
- apprendre de ses erreurs
- améliorer ses stratégies
- exécuter des tâches complexes sans supervision constante

---

# Architecture

```text
core/autonomy/
├── self_improver.py
├── strategy_engine.py
├── reflection_loop.py
├── goal_manager.py
├── failure_analyzer.py
└── learning_memory.py
```

---

# Self Improver

Créer :

```python
class SelfImprover:
    pass
```

Fonctionnalités :

- analyse performances passées
- identifie erreurs récurrentes
- propose améliorations
- ajuste stratégies agents

---

# Strategy Engine

Créer moteur de stratégie :

- choix dynamique d’approche
- sélection agent optimal
- adaptation selon contexte
- optimisation plan d’action

---

# Reflection Loop

Créer boucle réflexive :

```text
Action → Observation → Evaluation → Adjustment → Retry
```

---

# Goal Manager

Créer gestion objectifs :

- découpe objectifs complexes
- suivi progression
- validation étapes
- replanification dynamique

---

# Failure Analyzer

Créer analyseur d’échecs :

- classification erreurs
- root cause analysis
- suggestion correction
- pattern detection

---

# Learning Memory

Créer mémoire d’apprentissage :

- stocke succès
- stocke échecs
- stocke stratégies efficaces
- réutilisation future

---

# Contraintes

Utiliser :

- asyncio
- pydantic
- numpy (optionnel)
- logging

---

# Livrables

1. architecture complète
2. boucle autonomie
3. self improvement system
4. goal manager
5. failure analysis
6. learning memory
7. exemples usage

---

# Objectif final

ForgeCode doit évoluer dans le temps comme un agent intelligent adaptatif.
