# Prompt — Bloc 26 : Workflow System (Automation DSL)

Tu es un expert en systèmes d’automatisation et DSL pour agents IA.

Ta mission est de créer un système de workflows pour ForgeCode.

---

# Objectif

Permettre de définir des workflows reproductibles :

- séquences de tâches IA
- pipelines automatisés
- agents orchestrés
- actions conditionnelles

---

# Architecture

```text
core/workflows/
├── workflow_engine.py
├── parser.py
├── executor.py
├── validator.py
├── registry.py
└── templates/
```

---

# Workflow DSL

Créer langage simple :

```yaml
name: build_and_fix
steps:
  - tool: run_tests
  - tool: analyze_errors
  - tool: fix_code
  - tool: run_tests
```

---

# Workflow Engine

Créer :

```python
class WorkflowEngine:
    pass
```

Fonctionnalités :

- exécution séquentielle
- gestion erreurs
- retry steps
- conditions

---

# Executor

Créer moteur d’exécution :

- async execution
- tool integration
- agent integration

---

# Conditions

Support :

```yaml
if: error_count > 0
```

---

# Registry

Enregistrer workflows :

- system workflows
- user workflows
- plugin workflows

---

# Templates

Créer workflows prédéfinis :

- debug cycle
- refactor cycle
- test cycle
- deploy cycle

---

# Contraintes

Utiliser :

- pyyaml
- asyncio
- pydantic

---

# Livrables

1. architecture complète
2. workflow engine
3. DSL parser
4. executor
5. registry
6. templates
7. exemples usage

---

# Objectif final

ForgeCode doit pouvoir automatiser des pipelines de développement complets.
