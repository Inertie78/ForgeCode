# Prompt — Bloc 8 : Project Indexer

Tu es un expert en analyse statique de code et indexation de projets.

Ta mission est de construire le moteur d’indexation projet de ForgeCode.

---

# Architecture

```text
core/indexer/
├── scanner.py
├── analyzer.py
├── dependency_mapper.py
├── architecture_generator.py
└── project_summary.py
```

---

# Objectif

Créer un système capable de comprendre automatiquement un projet logiciel.

---

# Scanner

Créer :

```python
class ProjectScanner:
    pass
```

Fonctionnalités :

- scan récursif
- ignore .git/node_modules/venv
- détection fichiers importants
- métriques projet

---

# Analyzer

Créer :

```python
class ProjectAnalyzer:
    pass
```

Fonctionnalités :

- analyse structure
- analyse imports
- analyse dépendances
- analyse architecture

---

# Dependency Mapper

Créer graphe dépendances :

- fichiers
- modules
- fonctions
- classes

---

# Architecture Generator

Créer résumé architecture automatique :

- composants
- couches
- services
- dépendances

---

# Project Summary

Créer résumé projet intelligent :

- stack technique
- organisation
- points entrée
- architecture

---

# AST

Utiliser :

- tree-sitter

---

# Contraintes

Utiliser :

- pathlib
- tree-sitter
- asyncio
- pydantic

---

# Livrables

1. architecture complète
2. scanner projet
3. mapping dépendances
4. résumé architecture
5. analyse AST
6. graph relations
7. exemples usage
8. tests simples

---

# Objectif final

ForgeCode doit comprendre automatiquement un projet complexe.
